# VKU Assistant – Kế hoạch thực hiện

Đồ án môn Cloud Computing: chatbot RAG trả lời sinh viên về **quy chế, học vụ, học phí**, triển khai trên AWS.

- **Ngôn ngữ website và chatbot:** tiếng Anh
- **Frontend:** web đơn giản, có chatbot dạng popup, deploy trên **Vercel**
- **Backend:** FastAPI + RAG + Ollama (`qwen2.5:3b`), chạy trên **EC2**
- **Dữ liệu:** 41 file Markdown tiếng Anh (`vku-assistance-be/data/normalized_en`), lưu trên **S3**
- **Đăng nhập:** **Amazon Cognito**
- **Lịch sử trò chuyện:** mỗi tài khoản có **đúng 1 cuộc trò chuyện** với bot; toàn bộ tin nhắn được lưu trong **Amazon DynamoDB**
- **CI/CD:** Vercel (FE) + GitHub Actions → ECR → SSM (BE)

---

## 1. Các quyết định kỹ thuật đã chốt

| Hạng mục | Lựa chọn | Lý do |
|---|---|---|
| LLM | `qwen2.5:3b` qua Ollama | Không có bản "2.5b". Bản 3b cân bằng giữa chất lượng và tốc độ khi chạy trên CPU |
| Embedding | `nomic-embed-text` qua Ollama | Dữ liệu và câu hỏi đều tiếng Anh nên không cần model đa ngôn ngữ; model nhẹ (~270MB) |
| Vector DB | ChromaDB (lưu trên đĩa), snapshot lên S3 | Đơn giản, không tốn thêm dịch vụ, đủ cho 41 tài liệu |
| Backend | Python 3.11, FastAPI, LangChain, boto3 | Hệ sinh thái RAG phổ biến |
| Frontend | Next.js (App Router) + Tailwind + `aws-amplify` (Auth) | Deploy lên Vercel không cần cấu hình |
| HTTPS cho BE | Nginx + Let's Encrypt + domain miễn phí (DuckDNS) trỏ về Elastic IP | Vercel chạy HTTPS nên BE cũng phải HTTPS. Không dùng API Gateway vì giới hạn 30 giây và không hỗ trợ streaming |
| Xác thực API | FE gửi JWT của Cognito, BE verify bằng JWKS | Không cần dịch vụ trung gian |
| Lịch sử chat | DynamoDB, **1 bảng** `vku-assistant-messages` (PK `userId`, SK `messageId`), chế độ On-demand | Mỗi user chỉ có 1 cuộc trò chuyện, nên một partition cho mỗi user là đủ. Serverless, nằm trong Free Tier, truy vấn theo user rất nhanh |
| Deploy BE | Docker Compose trên EC2; image lưu trên ECR; deploy bằng SSM Run Command | Không mở cổng SSH, không lưu key trong GitHub |

> **Lưu ý về thuật ngữ:** RAG không "huấn luyện" model. Backend chỉ **index** tài liệu (cắt thành chunk, tạo embedding, lưu vào vector DB). Trong báo cáo nên gọi là *indexing pipeline*.

### 1.1. Chọn EC2

RAG đưa khoảng 1.500–3.000 token tài liệu vào mỗi prompt. Trên CPU, bước đọc prompt này phụ thuộc vào **số lõi thật**, nên 2 vCPU là điểm nghẽn.

| Instance | CPU / RAM | Giá tham khảo* | Dùng cho |
|---|---|---|---|
| t3.large | 2 vCPU / 8GB, burstable | ~0,083 USD/giờ | Dev, thử nghiệm. Nhớ bật **T3 Unlimited** |
| **c7g.xlarge** (Graviton, ARM) | 4 lõi thật / 8GB | ~0,145 USD/giờ | **Khuyên dùng cho demo** |
| c7i.xlarge (x86) | 4 vCPU / 8GB | ~0,18 USD/giờ | Chọn nếu muốn giữ x86 |
| g4dn.xlarge (GPU T4) | 4 vCPU / 16GB | ~0,53 USD/giờ | Nhanh nhất, nhưng đắt và thường phải xin tăng quota |

\*Giá us-east-1. Region Singapore đắt hơn khoảng 15–25%.

**Bộ nhớ cần dùng:** qwen2.5:3b khoảng 2,5GB, nomic-embed-text khoảng 0,3GB, API + Chroma khoảng 1GB, hệ điều hành khoảng 0,5GB. Tổng **dưới 5GB**, nên máy 8GB là đủ.

**Việc cần làm:** đo thực tế bằng `ollama run qwen2.5:3b --verbose` để lấy `prompt eval rate` và `eval rate`, rồi đưa số liệu vào báo cáo.

---

## 2. Kiến trúc

```
[Sinh viên]
    │
    ▼
Vercel ── Next.js (trang web + ChatWidget popup)
    │   1. Đăng nhập / đăng ký ──► Amazon Cognito User Pool
    │   2. GET /api/history (Authorization: Bearer <JWT>): tải lại tin nhắn cũ khi mở popup
    │   3. POST /api/chat (Authorization: Bearer <JWT>), nhận stream SSE
    ▼
EC2 (Elastic IP, Security Group chỉ mở 80/443)
 ├── nginx        : TLS (Let's Encrypt), reverse proxy, tắt buffering cho SSE
 ├── api (FastAPI): verify JWT → đọc lịch sử → retrieve → build prompt
 │                  → stream từ Ollama → lưu tin nhắn
 ├── ollama       : qwen2.5:3b + nomic-embed-text (model lưu trong volume)
 └── chroma data  : volume local, snapshot lên S3
    ▲                                ▲
    │ IAM Role (S3, DynamoDB, ECR, SSM)│ SSM Run Command (deploy)
    │                                │
    ├── S3 bucket                  GitHub Actions ──► ECR (image tag = commit SHA)
    │    ├── raw-docs/  (41 file .md)
    │    └── index/     (snapshot Chroma)
    └── DynamoDB
         └── vku-assistant-messages  (PK userId, SK messageId)
```

---

## 3. Cấu trúc repo (monorepo)

```
vku-assistance/
├── PLAN.md
├── README.md
├── .github/workflows/
│   ├── backend.yml          # test → build arm64 → ECR → SSM deploy → health check
│   └── reindex.yml          # chạy thủ công: rebuild index trên EC2
├── vku-assistance-be/
│   ├── data/normalized_en/  # dữ liệu gốc (regulations/, tuition-fees/)
│   ├── app/
│   │   ├── main.py          # khởi tạo FastAPI, gắn router, CORS, rate limit
│   │   ├── config.py        # đọc biến môi trường (pydantic-settings)
│   │   ├── auth.py          # verify JWT Cognito → lấy userId (sub)
│   │   ├── routers/
│   │   │   ├── chat.py          # POST /api/chat (SSE)
│   │   │   ├── history.py       # GET /api/history, feedback
│   │   │   └── admin.py         # POST /api/admin/reindex
│   │   ├── history/
│   │   │   ├── models.py        # Pydantic: Message
│   │   │   └── repository.py    # thao tác DynamoDB (boto3)
│   │   └── rag/
│   │       ├── loader.py    # đọc .md từ local hoặc S3, trích metadata
│   │       ├── chunker.py   # cắt theo heading Markdown, giữ nguyên bảng
│   │       ├── indexer.py   # embed rồi ghi vào Chroma, snapshot lên S3
│   │       ├── retriever.py # tìm top-k, lọc theo metadata
│   │       └── prompt.py    # system prompt + format context
│   ├── scripts/
│   │   ├── ingest.py        # CLI: python -m scripts.ingest --source local|s3
│   │   ├── upload_data.py   # đẩy data/ lên S3
│   │   ├── create_tables.py # tạo bảng DynamoDB (local hoặc AWS)
│   │   └── eval.py          # chạy bộ câu hỏi mẫu, đo chất lượng
│   ├── tests/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   └── .env.example
├── vku-assistance-fe/
│   ├── app/                 # các trang (dựng theo UI bạn gửi)
│   ├── components/ChatWidget.tsx   # popup: tải lịch sử, cuộn lên để xem tin cũ hơn
│   ├── lib/auth.ts          # cấu hình Amplify / Cognito
│   ├── lib/api.ts           # gọi /api/history, /api/chat, đọc stream SSE
│   └── .env.example
└── infra/
    ├── docker-compose.yml   # bản production (api, ollama, nginx)
    ├── docker-compose.dev.yml  # thêm dynamodb-local cho dev
    ├── nginx/default.conf
    ├── ec2/setup.sh         # cài Docker, AWS CLI, Certbot, pull model
    ├── ec2/deploy.sh        # được SSM gọi: pull image theo tag, restart api
    └── aws/                 # JSON policy cho IAM role (EC2, GitHub OIDC)
```

---

## 4. Thiết kế RAG

### 4.1. Dữ liệu

| Nhóm | Số file | Đặc điểm |
|---|---|---|
| `regulations/` | 13 | Văn bản dài, có cấu trúc chương/điều/khoản |
| `tuition-fees/` | 28 | Mỗi file ứng với một học kỳ/năm học và đối tượng cụ thể, nhiều bảng |

### 4.2. Metadata trích từ đường dẫn và tên file

- `category`: `regulation` hoặc `tuition`
- `academic_year`: ví dụ `2025-2026`
- `semester`: `1`, `2` hoặc `summer`
- `program`: `undergraduate`, `masters`, `national-defense`, `vocational-college`
- `source`: tên file. `section`: chuỗi heading, ví dụ `Chapter 3 > Article 12`

Ý nghĩa: các file học phí rất giống nhau. Nếu không lọc theo năm/học kỳ, hệ thống dễ trả lời nhầm năm. Retriever sẽ nhận diện năm và học kỳ trong câu hỏi bằng regex rồi lọc metadata trước khi tìm kiếm. Nếu câu hỏi không nêu năm, mặc định lấy **năm học mới nhất**.

### 4.3. Chunking

- Cắt theo heading Markdown (`#`, `##`, `###`) trước, sau đó cắt tiếp theo độ dài: khoảng 800 token, overlap khoảng 100.
- **Không cắt ngang bảng.** Nếu bảng quá dài thì chia theo hàng và lặp lại dòng tiêu đề bảng ở mỗi phần.
- Thêm chuỗi heading vào đầu mỗi chunk để chunk tự đủ ngữ cảnh khi đứng riêng.

### 4.4. Truy vấn và sinh câu trả lời

1. Đọc **6 tin nhắn gần nhất** của user từ DynamoDB để làm ngữ cảnh (xem mục 5). Cuộc trò chuyện có thể rất dài, nhưng chỉ vài tin cuối được đưa vào prompt, nên tốc độ không chậm dần theo thời gian.
2. Tạo câu truy vấn cho retriever: ghép câu hỏi hiện tại với câu hỏi trước đó của user, để câu hỏi nối tiếp như *"What about semester 2?"* vẫn tìm đúng tài liệu. Cách này không tốn thêm lượt gọi LLM.
3. Lọc metadata, lấy top-k = 4–5 chunk (có thể dùng MMR để giảm trùng lặp).
4. Đưa vào prompt theo định dạng `[n] (source, section)\n<nội dung>`, kèm lịch sử ngắn gọn. System prompt:

   > You are VKU Assistant, helping students of Vietnam-Korea University of Information and Communication Technology. Answer in English using ONLY the provided context. If the answer is not in the context, say you don't know and suggest contacting the Office of Academic Affairs. Cite sources as [n]. Be concise.

5. Stream câu trả lời bằng SSE, sau đó gửi danh sách nguồn cho FE hiển thị.
6. Lưu câu trả lời và nguồn vào DynamoDB.
7. Tham số Ollama: `temperature=0.2`, `num_ctx=4096`, `OLLAMA_KEEP_ALIVE=-1`.

### 4.5. Đánh giá chất lượng

- Tạo bộ khoảng 30 câu hỏi kèm đáp án mong đợi và file nguồn đúng (`scripts/eval_questions.json`).
- Đo **hit rate@k** (file nguồn đúng có nằm trong top-k không) và độ trễ trung bình.
- Đưa kết quả vào báo cáo.

---

## 5. Lưu lịch sử trò chuyện (DynamoDB)

### 5.1. Yêu cầu

- Mỗi tài khoản Cognito có **đúng 1 cuộc trò chuyện** với bot. Không có khái niệm "tạo hội thoại mới" hay danh sách hội thoại.
- **Lưu toàn bộ tin nhắn** của user và bot, không tự xóa (không dùng TTL).
- Mở popup là thấy lại các tin nhắn gần nhất; cuộn lên thì tải thêm tin cũ hơn.
- Mỗi user chỉ xem được tin nhắn của chính mình.

### 5.2. Thiết kế bảng

Chỉ cần **1 bảng** `vku-assistant-messages`, chế độ **On-demand (PAY_PER_REQUEST)**.

| Thuộc tính | Kiểu | Vai trò |
|---|---|---|
| `userId` | S | **Partition key**, lấy từ `sub` trong JWT Cognito. Mỗi user là một partition, tức là "cuộc trò chuyện" của user đó |
| `messageId` | S | **Sort key**, dạng ULID (có timestamp ở đầu), nên tin nhắn tự sắp xếp theo thời gian |
| `role` | S | `user` hoặc `assistant` |
| `content` | S | Nội dung tin nhắn (giới hạn độ dài câu hỏi; mỗi item DynamoDB tối đa 400KB) |
| `sources` | L | Danh sách nguồn `{source, section}` (chỉ có ở tin nhắn assistant) |
| `latencyMs` | N | Thời gian sinh câu trả lời, dùng cho thống kê trong báo cáo |
| `truncated` | BOOL | `true` nếu user đóng tab khi bot đang trả lời dở |
| `feedback` | S | `up` hoặc `down` (tùy chọn) |
| `createdAt` | S | ISO 8601 |

Không cần GSI hay LSI. Vì partition key chính là `sub` lấy từ JWT, **user không thể đọc tin nhắn của người khác** mà không cần thêm bước kiểm tra quyền nào.

### 5.3. Cách truy vấn

| Thao tác | Lệnh DynamoDB |
|---|---|
| Tải lịch sử khi mở popup | `Query` với `userId = :sub`, `ScanIndexForward=false`, `Limit=30`, rồi đảo ngược thứ tự để hiển thị |
| Tải tin cũ hơn khi cuộn lên | Như trên, thêm `ExclusiveStartKey` = cursor (`messageId` cũ nhất đang hiển thị) |
| Lấy ngữ cảnh cho LLM | `Query`, `ScanIndexForward=false`, `Limit=6` |
| Lưu tin nhắn | `PutItem` (tin nhắn user trước khi gọi LLM, tin nhắn assistant sau khi stream xong) |
| Feedback (tùy chọn) | `UpdateItem` với key `(userId=:sub, messageId)` và `ConditionExpression attribute_exists(messageId)` |

### 5.4. Luồng `/api/chat` có lịch sử

```
FE gửi { message: string }
 1. Verify JWT → userId = sub
 2. Query 6 tin nhắn gần nhất làm ngữ cảnh
 3. PutItem tin nhắn user → SSE event "meta": { userMessageId }
 4. Retrieve + stream các event "token" từ Ollama
 5. SSE event "sources", sau đó PutItem tin nhắn assistant
 6. SSE event "done": { assistantMessageId }
```

- FE **không gửi lịch sử lên**. Backend tự đọc lịch sử từ DynamoDB, nên client không thể chèn lịch sử giả vào prompt.
- Nếu user đóng tab giữa chừng: bắt sự kiện ngắt kết nối và vẫn lưu phần câu trả lời đã sinh, đánh dấu `truncated: true`.
- **Không có chức năng xóa lịch sử** (không có nút Clear chat): toàn bộ tin nhắn được giữ lại.

### 5.5. Môi trường dev và test

- `docker-compose.dev.yml` thêm service `amazon/dynamodb-local` ở cổng 8001. Backend dùng biến `DYNAMODB_ENDPOINT=http://dynamodb-local:8000`; trên AWS bỏ trống biến này.
- `scripts/create_tables.py` tạo bảng. Script dùng được cho cả local và AWS.
- Unit test dùng `moto` để giả lập DynamoDB: kiểm tra thứ tự tin nhắn, phân trang, và user A không thấy tin nhắn của user B.

### 5.6. Chi phí

On-demand cộng Free Tier (25GB lưu trữ). Mỗi tin nhắn chỉ vài KB, nên với quy mô đồ án chi phí **gần như 0 USD** dù lưu toàn bộ lịch sử.

---

## 6. API

| Method | Path | Auth | Mô tả |
|---|---|---|---|
| GET | `/health` | Không | Kiểm tra API, Ollama, vector DB và DynamoDB |
| GET | `/api/history?cursor=&limit=30` | JWT | Tin nhắn của user, mới nhất trước, có phân trang. Trả về `{ messages[], nextCursor }` |
| POST | `/api/chat` | JWT | Body `{ message }`, trả về SSE gồm `meta`, `token`, `sources`, `done` |
| POST | `/api/history/{messageId}/feedback` | JWT | `{ value: "up" \| "down" }` (tùy chọn) |
| POST | `/api/admin/reindex` | JWT + nhóm Cognito `admin` | Kéo dữ liệu từ S3 và build lại index |

Bảo vệ thêm:
- Rate limit theo user, ví dụ 10 request/phút (`slowapi`).
- CORS chỉ cho phép domain Vercel.
- Giới hạn độ dài câu hỏi.
- `userId` **luôn lấy từ JWT**, không bao giờ lấy từ body hay query string.

---

## 7. CI/CD

### 7.1. Frontend (Vercel)

- Import repo vào Vercel, đặt **Root Directory = `vku-assistance-fe`**.
- *Ignored Build Step*: `git diff --quiet HEAD^ HEAD -- .` để bỏ qua commit không đụng FE.
- Biến môi trường: `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_COGNITO_USER_POOL_ID`, `NEXT_PUBLIC_COGNITO_CLIENT_ID`, `NEXT_PUBLIC_COGNITO_REGION`.
- Mỗi PR có Preview URL riêng; merge vào `main` thì deploy production.

### 7.2. Backend (GitHub Actions)

```
push main (vku-assistance-be/** hoặc infra/**)
  1. test   : ruff + pytest
  2. build  : docker buildx linux/arm64 → push ECR :<sha>
  3. deploy : OIDC assume role → ssm send-command "/opt/vku/deploy.sh <sha>"
  4. verify : curl https://<api-domain>/health (retry)
```

- **Rollback:** chạy lại workflow bằng `workflow_dispatch` với SHA cũ.
- **GitHub Secrets:** `AWS_DEPLOY_ROLE_ARN`, `EC2_INSTANCE_ID`.
- **GitHub Variables:** `AWS_REGION`, `API_DOMAIN`, `ECR_REPO`.

### 7.3. Cập nhật dữ liệu

- `reindex.yml` (chạy thủ công) thực hiện `aws s3 sync data/ s3://.../raw-docs/`, sau đó dùng SSM gọi lệnh ingest trên EC2.
- Nâng cao (điểm cộng): S3 Event kích hoạt Lambda, Lambda gọi `/api/admin/reindex`.

### 7.4. Quy trình nhánh

`feature/*` → PR vào `dev` → PR vào `main`. Mỗi PR chạy test BE và có Preview của Vercel.

---

## 8. Tài nguyên AWS cần tạo

| Tài nguyên | Cấu hình chính |
|---|---|
| S3 bucket `vku-assistant-<suffix>` | Chặn public access, bật versioning; prefix `raw-docs/` và `index/` |
| Cognito User Pool | Đăng nhập bằng email, xác minh email; App Client là public client (không secret); nhóm `admin` |
| ECR repo `vku-assistant-api` | Lifecycle policy giữ 10 image gần nhất |
| DynamoDB `vku-assistant-messages` | On-demand; PK `userId` (S), SK `messageId` (S); không TTL; mã hóa mặc định; (tùy chọn) bật PITR để backup |
| IAM Role cho EC2 | S3 read/write trên bucket; DynamoDB `PutItem`, `Query`, `UpdateItem`, `DescribeTable` **chỉ trên ARN của bảng `vku-assistant-messages`**; `AmazonEC2ContainerRegistryReadOnly`; `AmazonSSMManagedInstanceCore` |
| IAM OIDC provider + Role `gh-deploy` | Chỉ tin `repo:<owner>/<repo>:ref:refs/heads/main`; quyền push ECR và `ssm:SendCommand` trên instance |
| EC2 | Ubuntu 24.04 (arm64 nếu dùng c7g), EBS gp3 30GB, Elastic IP, Security Group mở 80/443 (22 đóng, vào máy bằng SSM Session Manager) |
| AWS Budget | Cảnh báo khi chi phí vượt 10 USD |
| (Tùy chọn) CloudWatch Agent | Log API, alarm khi CPU cao |

---

## 9. Lộ trình

| Giai đoạn | Nội dung | Thời gian | Kết quả |
|---|---|---|---|
| **1. Khung dự án** | Tạo cấu trúc repo, `.env.example`, Docker Compose cho dev, README | 0,5 ngày | Chạy được `docker compose up` ở máy local |
| **2. RAG local** | loader, chunker (có metadata), indexer, retriever, `/api/chat` dạng stream; bộ câu hỏi đánh giá | 3–4 ngày | Hỏi đáp đúng trên máy local, có số liệu hit rate |
| **3. Auth** | Tạo Cognito; `auth.py` verify JWT; nhóm admin | 1 ngày | API từ chối request không có token |
| **3b. Lịch sử chat** | DynamoDB Local, `create_tables.py`, `history/repository.py`, API `/api/history`, gắn lịch sử vào `/api/chat`, test bằng `moto` | 1 ngày | Đóng/mở popup hoặc đăng nhập lại vẫn thấy toàn bộ tin nhắn cũ (ở máy local) |
| **4. Frontend** | Dựng UI (khi bạn gửi), luồng đăng nhập, ChatWidget (tải lịch sử khi mở, cuộn lên để tải thêm, stream, nguồn trích dẫn) | 2–3 ngày | FE local chat được với BE local, có lịch sử |
| **5. Hạ tầng AWS** | S3, DynamoDB, ECR, IAM, EC2, Elastic IP, DuckDNS, Nginx, Certbot; upload dữ liệu và ingest | 1–2 ngày | API chạy HTTPS trên EC2 |
| **6. CI/CD** | OIDC role, `backend.yml`, `reindex.yml`, nối Vercel | 1 ngày | Push code là tự deploy |
| **7. Hoàn thiện** | Rate limit, CloudWatch, Budget, đo hiệu năng các loại EC2, sơ đồ kiến trúc, báo cáo, video demo | 2 ngày | Bản nộp |

### Checklist

- [ ] Khởi tạo git repo ở thư mục gốc, thêm `.gitignore` (`.env`, `chroma/`, `node_modules/`, `.next/`)
- [ ] Khung backend + Dockerfile + `docker-compose.dev.yml`
- [ ] Pipeline ingest chạy với `--source local`
- [ ] `/api/chat` stream SSE và trả về nguồn
- [ ] Bộ câu hỏi đánh giá + `scripts/eval.py`
- [ ] Cognito User Pool + verify JWT
- [ ] DynamoDB Local + `create_tables.py` + repository lịch sử chat
- [ ] API `/api/history` + gắn lịch sử vào `/api/chat`
- [ ] Test lịch sử chat (`moto`): thứ tự, phân trang, tách biệt giữa các user
- [ ] FE: UI + đăng nhập + ChatWidget (có lịch sử)
- [ ] Tạo bảng DynamoDB trên AWS + cấp quyền IAM cho EC2
- [ ] S3 + upload dữ liệu + ingest `--source s3`
- [ ] EC2 + Nginx + HTTPS
- [ ] ECR + OIDC + GitHub Actions
- [ ] Vercel + biến môi trường
- [ ] Rate limit, CloudWatch, Budget alert
- [ ] Báo cáo + sơ đồ + demo

---

## 10. Rủi ro và cách xử lý

| Rủi ro | Cách xử lý |
|---|---|
| CPU chậm, phải chờ lâu mới thấy chữ đầu tiên | Dùng c7g.xlarge khi demo; giới hạn top-k và độ dài chunk; stream để người dùng thấy câu trả lời ngay |
| t3 hết CPU credit | Bật T3 Unlimited hoặc đổi sang dòng c7 |
| Trả lời nhầm năm học / học kỳ | Lọc metadata; mặc định lấy năm mới nhất; prompt yêu cầu ghi rõ năm học trong câu trả lời |
| Model 3b tự bịa thông tin | Prompt "chỉ dùng context", temperature thấp, bắt buộc trích nguồn |
| Một người spam làm treo máy | Rate limit theo user; Ollama chỉ xử lý 1–2 request song song (`OLLAMA_NUM_PARALLEL`) |
| Chi phí phát sinh | Tắt EC2 khi không dùng; đặt Budget alert; xóa tài nguyên sau khi chấm |
| Lộ secret | Dùng OIDC thay cho access key; `.env` nằm trong `.gitignore`; dùng IAM Role cho EC2 |
