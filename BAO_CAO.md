# VKU Assistant: Chatbot RAG hỗ trợ sinh viên trên AWS

**Báo cáo đồ án môn Cloud Computing**

| | |
|---|---|
| Website | https://vku-assistant.vercel.app |
| API | https://vku-assistant-team1.duckdns.org (kiểm tra tình trạng tại `/health`) |
| Mã nguồn | https://github.com/fino-2401ft/vku-assistant |
| Nhóm thực hiện | Team 1 |

## Mục lục

1. [Giới thiệu](#1-giới-thiệu)
2. [Kiến trúc hệ thống](#2-kiến-trúc-hệ-thống)
3. [Chuẩn hóa dữ liệu](#3-chuẩn-hóa-dữ-liệu)
4. [Xây dựng RAG](#4-xây-dựng-rag)
5. [Đánh giá chất lượng](#5-đánh-giá-chất-lượng)
6. [Triển khai hệ thống](#6-triển-khai-hệ-thống)
7. [Tự động hóa deploy (CI/CD)](#7-tự-động-hóa-deploy-cicd)
8. [Bảo mật](#8-bảo-mật)
9. [Hạn chế và hướng phát triển](#9-hạn-chế-và-hướng-phát-triển)

---

## 1. Giới thiệu

### 1.1. Bài toán

Thông tin về quy chế, thi cử, tuyển sinh và học phí của trường nằm rải rác trong nhiều văn bản dài. Sinh viên khó tìm nhanh câu trả lời đúng cho trường hợp của mình.

VKU Assistant là chatbot trả lời các câu hỏi này bằng tiếng Anh, dựa trên tài liệu của trường và kèm nguồn tham chiếu. Nếu tài liệu không có thông tin, bot được yêu cầu nói rõ là không tìm thấy thay vì tự đoán.

### 1.2. Chức năng

- Đăng ký, đăng nhập bằng email, có mã xác nhận.
- Hỏi đáp trong khung chat, câu trả lời hiện dần từng chữ.
- Hiểu câu hỏi nối tiếp, ví dụ "What about the bachelor program?".
- Hiển thị tài liệu nguồn của câu trả lời.
- Lưu lịch sử trò chuyện theo tài khoản.

### 1.3. Công nghệ

| Thành phần | Công nghệ | Lý do chọn |
|---|---|---|
| Frontend | Next.js, Tailwind CSS, deploy trên Vercel | Tự build và deploy khi có code mới |
| Backend | Python 3.11, FastAPI | Hỗ trợ tốt việc truyền câu trả lời theo luồng (SSE) |
| Mô hình ngôn ngữ | `qwen2.5:3b` chạy bằng Ollama | Đủ nhỏ để chạy trên CPU, không tốn phí theo lượt gọi |
| Mô hình embedding | `nomic-embed-text` chạy bằng Ollama | Nhẹ, phù hợp dữ liệu tiếng Anh |
| Cơ sở dữ liệu vector | ChromaDB | Lưu trên đĩa, không cần thêm dịch vụ |
| Đăng nhập | Amazon Cognito | Không phải tự quản lý mật khẩu |
| Lịch sử chat | Amazon DynamoDB | Serverless, truy vấn nhanh theo người dùng |
| Lưu tài liệu | Amazon S3 | Nơi lưu tài liệu và bản sao index |
| Máy chủ | Amazon EC2 `c7g.xlarge` (ARM, 4 vCPU, 8 GB RAM) | Chạy được LLM trên CPU |
| CI/CD | GitHub Actions, Amazon ECR, AWS Systems Manager | Tự động kiểm thử, đóng gói và deploy |

---

## 2. Kiến trúc hệ thống

```mermaid
flowchart TB
    user([Sinh viên]) --> web[Website Next.js<br/>Vercel]
    web -->|Đăng nhập| cognito[Amazon Cognito]
    web -->|HTTPS kèm JWT| nginx

    subgraph ec2[Amazon EC2]
        nginx[Nginx<br/>HTTPS] --> api[FastAPI<br/>xử lý RAG]
        api --> ollama[Ollama<br/>qwen2.5:3b<br/>nomic-embed-text]
        api --> chroma[(ChromaDB)]
    end

    api -->|Lịch sử chat| dynamo[(DynamoDB)]
    api -->|Tài liệu, bản sao index| s3[(Amazon S3)]
```

Trên EC2 có 3 container chạy bằng Docker Compose: `nginx`, `api` và `ollama`. Chỉ Nginx mở cổng 80 và 443 ra internet. API và Ollama chỉ nhận kết nối trong mạng nội bộ của Docker.

### Luồng xử lý một câu hỏi

1. Website gửi câu hỏi kèm mã đăng nhập (JWT) tới `POST /api/chat`.
2. API kiểm tra JWT với Cognito và lấy mã người dùng từ đó.
3. API đọc 6 tin nhắn gần nhất trong DynamoDB để hiểu ngữ cảnh, rồi lưu câu hỏi mới.
4. Phần RAG tìm thông tin và tạo câu trả lời (xem mục 4).
5. Câu trả lời được truyền dần về website qua Server-Sent Events.
6. API lưu câu trả lời và nguồn tham chiếu vào DynamoDB.

### Thiết kế bảng lịch sử chat

Bảng `vku-assistant-messages` dùng `userId` làm partition key và `messageId` (dạng ULID, sắp xếp được theo thời gian) làm sort key. Vì `userId` luôn lấy từ JWT, người dùng không thể đọc tin nhắn của người khác.

---

## 3. Chuẩn hóa dữ liệu

Chất lượng của RAG phụ thuộc nhiều vào dữ liệu. Văn bản quy chế được viết cho người đọc, có nhiều phần mở đầu pháp lý, bảng biểu và từ viết tắt. Nếu đưa nguyên văn vào, mô hình nhỏ dễ đọc sai.

### 3.1. Bộ dữ liệu

Toàn bộ tài liệu ở dạng Markdown tiếng Anh, đặt trong `vku-assistance-be/data/normalized_en/`:

| Thư mục | Số file | Nội dung | Cách sử dụng |
|---|---|---|---|
| `regulations/` | 13 | Quy chế đào tạo, thi cử, tuyển sinh, tốt nghiệp, tiếng Anh | Cắt đoạn và tìm kiếm |
| `notices/` | 2 | Thông báo thu học phí, hạn nộp | Cắt đoạn và tìm kiếm |
| `tuition-fees/` | 29 | Bảng học phí theo học kỳ, khóa, ngành | Tra cứu bảng chính xác |
| `admissions/` | 1 | Điểm chuẩn 2026 của 22 chương trình | Tra cứu bảng chính xác |
| `faq/` | 1 | 19 câu trả lời soạn sẵn từ các tài liệu trên | So khớp câu hỏi |
| **Tổng** | **46** | | |

### 3.2. Các bước chuẩn hóa

```mermaid
flowchart LR
    a[Văn bản gốc] --> b[Markdown<br/>tiếng Anh] --> c[Gắn metadata] --> d[Làm sạch] --> e[Chuyển bảng<br/>thành câu] --> f[Sẵn sàng<br/>tạo index]
```

**Bước 1. Chuyển sang Markdown tiếng Anh.** Cấu trúc chương, điều, khoản được giữ bằng các cấp tiêu đề `#`, `##`, `###`. Bảng học phí dùng chung một mẫu cột: nhóm ngành, hệ đào tạo, khóa, số tiền, trạng thái, nguồn.

**Bước 2. Gắn metadata.** File `loader.py` lấy loại tài liệu, năm học, học kỳ và chương trình từ thư mục và tên file. Nếu nội dung file học phí ghi năm học khác với tên file, hệ thống ưu tiên nội dung.

**Bước 3. Làm sạch quy chế.** File `cleaner.py` tự động xử lý khi đọc tài liệu:

| Vấn đề | Cách xử lý | Ví dụ |
|---|---|---|
| Phần căn cứ pháp lý lặp lại ở nhiều văn bản | Bỏ, chỉ giữ tên, số hiệu và khóa áp dụng | `Pursuant to...` |
| Khối YAML lặp lại bảng phía trên | Bỏ | |
| Số viết hai lần | Giữ một | `15 (fifteen)` → `15` |
| Công thức LaTeX đơn giản | Đổi thành ký tự thường | `$\ge 9.0$` → `>= 9.0` |
| Từ viết tắt tiếng Việt | Thay bằng tên đầy đủ | `KT&ĐBCLGD Office` → `Testing and Educational Quality Assurance Office` |

**Bước 4. Chuyển bảng điểm thành câu.** Mô hình nhỏ khó hiểu bảng Markdown vì giá trị nằm xa tên cột. Mỗi dòng của bảng điểm được viết thành một câu đầy đủ:

```text
Trước:  | 4 | From 4.0 to below 5.5 | D | 1.0 |

Sau:    You PASS the course with grade D if your score is from 4.0
        to below 5.5 out of 10 (1.0 on the 4-point scale).
```

Để chọn cách chuyển bảng, nhóm thử 16 câu hỏi về bảng, mỗi câu hỏi 2 lần, chỉ dùng mô hình và không dùng câu trả lời soạn sẵn:

| Cách biểu diễn bảng | Số câu đúng |
|---|---|
| `Tên cột: giá trị` | 16/32 |
| **Mỗi dòng thành một câu đầy đủ (được chọn)** | **20/32** |
| Câu đầy đủ và mỗi bảng là một chunk riêng | 20/32 |

Viết thành câu cho kết quả tốt hơn, nhưng mô hình vẫn hay sai khi so sánh số. Vì vậy việc so sánh điểm được giao cho code xử lý (mục 4.4).

### 3.3. Nguyên tắc kiểm soát nội dung

- Không suy đoán thông tin còn thiếu. Ví dụ, chưa có học phí khóa 2026 nên bot nói rõ là chưa có, không lấy mức của khóa 2025 thay thế.
- Thông tin quan trọng phải dẫn được về tài liệu gốc.
- Khi tài liệu gốc thay đổi, phải cập nhật cả câu trả lời soạn sẵn liên quan.

---

## 4. Xây dựng RAG

### 4.1. RAG có "train" mô hình không?

**Không.** Trọng số của `qwen2.5:3b` và `nomic-embed-text` được giữ nguyên. RAG (Retrieval-Augmented Generation) tìm đoạn tài liệu liên quan rồi đưa cho mô hình đọc ngay lúc trả lời.

Công việc tương ứng với "train" trong dự án này là **tạo index (indexing)**: xử lý tài liệu, tạo vector và lưu vào cơ sở dữ liệu.

| | Fine-tune (huấn luyện thêm) | RAG (dự án này) |
|---|---|---|
| Thay đổi mô hình | Có | Không |
| Cập nhật dữ liệu mới | Phải huấn luyện lại | Chỉ cần tạo lại index |
| Yêu cầu phần cứng | Thường cần GPU | CPU là đủ để tạo index |
| Dẫn nguồn | Khó | Dễ |

RAG phù hợp hơn vì học phí và thông báo thay đổi theo từng học kỳ.

### 4.2. Quy trình tạo index

```mermaid
flowchart LR
    s3[(Tài liệu<br/>trên S3)] --> clean[Làm sạch]
    clean --> chunk[Cắt thành<br/>chunk]
    chunk --> embed[Tạo vector]
    embed --> chroma[(ChromaDB)]
    clean --> tables[(Bảng học phí,<br/>điểm chuẩn)]
    clean --> faq[(Câu trả lời<br/>soạn sẵn)]
```

1. **Cắt đoạn (chunking).** Tài liệu được cắt theo tiêu đề trước, sau đó theo độ dài khoảng 1.500 ký tự, phần gối nhau tối đa 200 ký tự. Mỗi chunk có thêm tên tài liệu, tên điều khoản và khóa áp dụng ở đầu để tự đủ ngữ cảnh.
2. **Tạo vector (embedding).** `nomic-embed-text` chuyển mỗi chunk thành một vector. Chunk có ý nghĩa gần nhau sẽ có vector gần nhau.
3. **Lưu trữ.** Vector được lưu vào ChromaDB. Bảng học phí, điểm chuẩn và câu trả lời soạn sẵn được lưu thành file JSON.
4. **Công bố.** Mỗi lần tạo index ghi vào một thư mục riêng, chỉ chuyển sang dùng khi đã hoàn tất. Nếu quá trình bị lỗi, bot vẫn dùng index cũ. Bản index mới được sao lưu lên S3.

Kết quả hiện tại: **290 chunk**, **282 dòng học phí**, **22 chương trình tuyển sinh** và **19 câu trả lời soạn sẵn**.

Lệnh tạo index trên máy cá nhân:

```bash
ollama pull qwen2.5:3b
ollama pull nomic-embed-text

cd vku-assistance-be
python -m scripts.ingest
```

### 4.3. Quy trình trả lời

```mermaid
flowchart TD
    q([Câu hỏi]) --> t{Hỏi học phí hoặc<br/>điểm chuẩn?}
    t -->|Có| table[Tra bảng,<br/>code viết câu trả lời]
    t -->|Không| f{Khớp câu hỏi<br/>thường gặp?}
    f -->|Có| ready[Câu trả lời soạn sẵn,<br/>code so sánh điểm]
    f -->|Không| search[Tìm 3 chunk<br/>phù hợp nhất]
    search --> llm[qwen2.5:3b viết<br/>câu trả lời]
```

Một câu hỏi đi theo một trong ba đường:

| Đường xử lý | Dùng cho | Lý do |
|---|---|---|
| Tra bảng | Mức học phí, điểm chuẩn | Số liệu phải chính xác tuyệt đối, không để mô hình tự viết |
| Câu trả lời soạn sẵn | Điểm qua môn, điều kiện tốt nghiệp, hoãn thi, nộp học phí... | Nhanh và ổn định cho câu hỏi phổ biến |
| Tìm kiếm và mô hình | Các câu còn lại | Trả lời được nhiều dạng câu hỏi về quy chế |

### 4.4. Các kỹ thuật chính

**Tìm kiếm kết hợp (hybrid search).** Hệ thống chạy song song hai cách tìm rồi gộp thứ hạng bằng Reciprocal Rank Fusion:
- Tìm theo vector: bắt được câu hỏi khác từ ngữ nhưng cùng ý nghĩa.
- Tìm theo từ khóa (BM25): bắt đúng thuật ngữ, con số, tên riêng.

Câu hỏi cũng được bổ sung từ đồng nghĩa, ví dụ "postpone" được thêm "deferral" vì quy chế dùng từ này.

**So khớp câu hỏi thường gặp.** Một câu trả lời soạn sẵn chỉ được dùng khi câu hỏi vừa chứa các từ bắt buộc, vừa có độ tương đồng vector từ 0,70 trở lên. Hai điều kiện này giảm khả năng trả lời nhầm chủ đề.

**Code so sánh điểm.** Khi sinh viên nêu điểm cụ thể, code đưa ra kết luận. Ví dụ với câu "I got 3.9 in maths. Did I fail?", code kết luận là trượt (điểm F). Khi thử nghiệm, `qwen2.5:3b` từng trả lời sai chính câu này.

**Hạn chế bịa thông tin.** Prompt yêu cầu mô hình chỉ dùng tài liệu được cung cấp và trả lời một câu cố định khi không tìm thấy. Nhiệt độ sinh văn bản đặt thấp (0,2).

**Dẫn nguồn bằng code.** Hệ thống so nội dung câu trả lời với các chunk để xác định nguồn, vì mô hình nhỏ thường trích dẫn sai.

### 4.5. Tham số chính

| Tham số | Giá trị | Ý nghĩa |
|---|---|---|
| `TOP_K` | 3 | Số chunk đưa vào mô hình |
| `CHUNK_MAX_CHARS` | 1500 | Độ dài mục tiêu của chunk |
| `CHUNK_OVERLAP_CHARS` | 200 | Phần gối nhau tối đa giữa hai chunk |
| `LLM_TEMPERATURE` | 0.2 | Thấp để câu trả lời ổn định |
| `LLM_NUM_CTX` | 4096 | Số token tối đa mô hình đọc được |

---

## 5. Đánh giá chất lượng

Bộ đánh giá có 56 câu hỏi về tuyển sinh, thi cử, học phí, học vụ, tốt nghiệp và câu hỏi ngoài phạm vi. Mỗi câu có đáp án mong đợi và tài liệu nguồn đúng.

| Chỉ số | Kết quả |
|---|---|
| Tìm đúng tài liệu nguồn | 53/53 câu có nguồn |
| Câu trả lời đạt (kiểm tra tự động theo từ khóa) | 54/56 |
| Thời gian trung bình, máy cá nhân có GPU | 0,8 giây |
| Thời gian trung bình, EC2 không có GPU | 8,1 giây (đo trên 4 câu) |
| Kiểm thử tự động của backend | 61/61 đạt |

**Cách hiểu đúng các con số này:**

- Bộ câu hỏi được dùng trong lúc cải tiến hệ thống, và một số câu trùng với câu trả lời soạn sẵn. Vì vậy kết quả 54/56 **cao hơn** mức có thể đạt được với câu hỏi hoàn toàn mới.
- Thời gian trên EC2 gộp cả câu tra bảng (nhanh) và câu phải qua mô hình (chậm). Số mẫu còn ít nên chỉ mang tính tham khảo.

Hai câu chưa đạt:
- Học phí của sinh viên quốc tế: bot trả lời không tìm thấy dù tài liệu có ghi.
- Thời điểm nhận hóa đơn học phí: trả lời đúng nhưng thiếu chi tiết gửi qua email.

Chạy lại đánh giá:

```bash
python -m scripts.eval               # đầy đủ
python -m scripts.eval --retrieval   # chỉ đo phần tìm tài liệu
```

---

## 6. Triển khai hệ thống

Phần này mô tả cách dựng hệ thống từ đầu. Các giá trị trong `<...>` cần thay bằng giá trị thật. Region sử dụng là `ap-southeast-1` (Singapore).

### Bước 1. Tạo tài nguyên AWS

| Dịch vụ | Cấu hình |
|---|---|
| S3 | 1 bucket, chặn truy cập công khai |
| Cognito | User Pool đăng nhập bằng email; App client không có client secret |
| DynamoDB | Bảng `vku-assistant-messages`, khóa `userId` (String) và `messageId` (String), chế độ On-demand |
| ECR | Repository `vku-assistant-api` |

### Bước 2. Tạo IAM role

- **Role cho EC2:** dùng policy trong `infra/aws/ec2-role-policy.json`, thêm `AmazonSSMManagedInstanceCore` và `AmazonEC2ContainerRegistryReadOnly`.
- **Role cho GitHub Actions (`gh-deploy`):** dùng OIDC provider của GitHub, trust policy trong `infra/aws/github-oidc-trust.json` và quyền trong `infra/aws/github-deploy-policy.json`.

### Bước 3. Tạo máy chủ EC2

1. Tạo máy Ubuntu 24.04 ARM, loại `c7g.xlarge`, gắn role ở bước 2.
2. Security Group chỉ mở cổng 80 và 443. Không mở cổng 22, quản trị qua Session Manager.
3. Gắn Elastic IP và trỏ tên miền DuckDNS về IP này.
4. Trên máy chủ, chạy script cài Docker, AWS CLI và chứng chỉ HTTPS:

```bash
sudo API_DOMAIN=<ten-mien> CERT_EMAIL=<email> bash setup.sh
```

### Bước 4. Cấu hình máy chủ

Chép `infra/ec2/deploy.sh` vào `/opt/vku/` và cấp quyền chạy, sau đó tạo hai file:

`/opt/vku/deploy.env`:

```ini
AWS_REGION=ap-southeast-1
ECR_REGISTRY=<account-id>.dkr.ecr.ap-southeast-1.amazonaws.com
ECR_REPO=vku-assistant-api
S3_BUCKET=<ten-bucket>
API_DOMAIN=<ten-mien>
```

`/opt/vku/.env` (các biến chính, mẫu đầy đủ trong `vku-assistance-be/.env.example`):

```ini
APP_ENV=production
AUTH_DISABLED=false
CORS_ORIGINS=https://vku-assistant.vercel.app
COGNITO_REGION=ap-southeast-1
COGNITO_USER_POOL_ID=<user-pool-id>
COGNITO_CLIENT_ID=<client-id>
AWS_REGION=ap-southeast-1
S3_BUCKET=<ten-bucket>
DYNAMODB_TABLE=vku-assistant-messages
DYNAMODB_ENDPOINT=
TOP_K=3
CHUNK_MAX_CHARS=1500
CHUNK_OVERLAP_CHARS=200
```

### Bước 5. Cấu hình GitHub

Vào **Settings** của repo, tạo environment tên `production`, rồi thêm:

| Loại | Tên | Giá trị |
|---|---|---|
| Secret | `AWS_DEPLOY_ROLE_ARN` | ARN của role `gh-deploy` |
| Secret | `EC2_INSTANCE_ID` | Mã máy EC2 |
| Variable | `AWS_REGION` | `ap-southeast-1` |
| Variable | `S3_BUCKET` | Tên bucket |
| Variable | `API_DOMAIN` | Tên miền của API |

### Bước 6. Deploy backend và tạo index

1. Push code lên `main`, hoặc chạy thủ công workflow **backend-ci-cd**. Ở lần deploy đầu tiên, bước kiểm tra `/health` có thể báo lỗi vì chưa có mô hình.
2. Tải mô hình trên EC2 (chỉ làm một lần):

```bash
docker exec vku-ollama ollama pull qwen2.5:3b
docker exec vku-ollama ollama pull nomic-embed-text
```

3. Chạy workflow **reindex-documents** để đưa tài liệu lên S3 và tạo index.
4. Mở `https://<ten-mien>/health`, kết quả phải là `"status":"ok"`.

### Bước 7. Deploy frontend lên Vercel

1. Import repo vào Vercel, đặt **Root Directory** là `vku-assistance-fe`.
2. Thêm biến môi trường: `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_COGNITO_REGION`, `NEXT_PUBLIC_COGNITO_USER_POOL_ID`, `NEXT_PUBLIC_COGNITO_CLIENT_ID`.
3. Bấm **Deploy**.
4. Đặt `CORS_ORIGINS` trong `/opt/vku/.env` đúng với tên miền Vercel (không có `/` ở cuối), rồi khởi động lại API:

```bash
cd /opt/vku
docker compose --env-file .env.deploy up -d --force-recreate api
docker restart vku-nginx
```

### Chạy thử trên máy cá nhân

Không cần Docker hay tài khoản AWS, chỉ cần Ollama và index đã tạo ở mục 4.2:

```bash
# Cửa sổ 1: API tại http://127.0.0.1:8000
cd vku-assistance-be
pip install -r requirements-dev.txt
python -m scripts.demo

# Cửa sổ 2: website tại http://localhost:3000
# Trước đó tạo file .env.local có dòng: NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
cd vku-assistance-fe
npm install
npm run dev
```

Ở chế độ này, đăng nhập là giả lập và lịch sử chat mất khi tắt API.

---

## 7. Tự động hóa deploy (CI/CD)

Khi có thay đổi, tùy phần được sửa mà một trong ba quy trình sau được dùng:

| Thay đổi | Quy trình | Cách kích hoạt |
|---|---|---|
| Code backend hoặc hạ tầng | `backend-ci-cd` | Tự động khi push lên `main` |
| Code frontend | Vercel | Tự động khi push lên `main` |
| Tài liệu trong `data/` | `reindex-documents` | Chạy thủ công trên GitHub Actions |

### 7.1. Backend

```mermaid
flowchart TD
    push([Push lên main]) --> test[Kiểm tra code<br/>ruff và pytest]
    test -->|Lỗi| stop([Dừng,<br/>bản cũ vẫn chạy])
    test -->|Đạt| build[Build Docker image<br/>cho ARM64]
    build --> ecr[Đẩy image lên ECR<br/>tag là mã commit]
    ecr --> ssm[Gọi deploy.sh trên EC2<br/>qua AWS SSM]
    ssm --> health[Kiểm tra /health]
    health --> done([Hoàn tất])
```

1. **Kiểm tra:** chạy `ruff` (chuẩn code) và `pytest`. Nếu lỗi, quy trình dừng, không deploy.
2. **Xác thực AWS:** GitHub dùng OIDC để nhận quyền tạm thời. Không lưu access key trong GitHub.
3. **Đóng gói:** build Docker image cho ARM64, gắn tag bằng mã commit và đẩy lên ECR.
4. **Deploy:** gửi lệnh qua AWS Systems Manager để EC2 chạy `deploy.sh`. Script tải image mới và khởi động lại container API. Không cần mở SSH.
5. **Xác nhận:** gọi `/health` nhiều lần cho đến khi hệ thống sẵn sàng. Nếu không thành công, workflow báo lỗi.

Với pull request, GitHub chỉ chạy bước kiểm tra, không deploy.

### 7.2. Frontend

Vercel theo dõi repo GitHub. Khi có code mới trên `main`, Vercel tự build và thay bản đang chạy. Với các nhánh khác, Vercel tạo link xem trước. Link này chưa gọi được API vì CORS chỉ cho phép tên miền chính.

### 7.3. Cập nhật tài liệu

1. Sửa hoặc thêm file `.md` trong `vku-assistance-be/data/normalized_en/` và push lên `main`.
2. Trên GitHub, vào **Actions** → **reindex-documents** → **Run workflow**.
3. Workflow đồng bộ tài liệu lên S3, gọi EC2 tạo index mới và lưu bản sao lên S3.
4. API tự nhận index mới, không cần khởi động lại.

Bước này chạy thủ công có chủ đích. Nếu một lần push có cả code và tài liệu, hai quy trình chạy cùng lúc có thể khiến index được tạo bằng code cũ. **Luôn chờ `backend-ci-cd` hoàn tất rồi mới chạy `reindex-documents`.**

### 7.4. Quay lại phiên bản cũ (rollback)

Vào **Actions** → **backend-ci-cd** → **Run workflow**, nhập mã commit của phiên bản muốn quay lại vào ô `tag`. Hệ thống dùng lại image có sẵn trên ECR nên không phải build lại.

Với frontend, chọn một bản deploy cũ trong trang quản lý Vercel để khôi phục.

---

## 8. Bảo mật

| Rủi ro | Biện pháp |
|---|---|
| Lộ khóa AWS | Dùng IAM role và OIDC, không lưu access key trong code hay GitHub |
| Truy cập trái phép máy chủ | Không mở cổng SSH, quản trị qua Session Manager |
| Gọi API khi chưa đăng nhập | API kiểm tra JWT của Cognito, trả về lỗi 401 |
| Xem lịch sử của người khác | Mã người dùng lấy từ JWT, không nhận từ client |
| Website lạ gọi API | CORS chỉ cho phép tên miền của website (có tác dụng với trình duyệt) |
| Gửi quá nhiều yêu cầu | Giới hạn 10 câu hỏi mỗi phút, mỗi câu tối đa 1.000 ký tự |
| Nghe lén đường truyền | HTTPS bằng chứng chỉ Let's Encrypt |
| Cấp quyền quá rộng | Quyền của role giới hạn theo từng tài nguyên, trừ vài quyền AWS không cho giới hạn |

---

## 9. Hạn chế và hướng phát triển

### 9.1. Hạn chế

- **Tốc độ:** câu hỏi phải qua mô hình còn chậm do EC2 không có GPU.
- **Khả năng suy luận:** mô hình 3 tỷ tham số có thể hiểu sai câu hỏi phức tạp, nhất là câu cần so sánh số hoặc kết hợp nhiều quy định.
- **Dữ liệu:** chưa có học phí khóa 2026. Điểm chuẩn chỉ có năm 2026 và 2 phương thức xét tuyển.
- **Ngôn ngữ:** chỉ hỗ trợ tiếng Anh.
- **Độ sẵn sàng:** chỉ có một máy EC2. Nếu máy dừng, chatbot ngừng hoạt động.

### 9.2. Hướng phát triển

- Đánh giá bằng câu hỏi thật từ sinh viên, tách riêng khỏi bộ câu hỏi dùng khi phát triển.
- Thử mô hình lớn hơn hoặc máy có GPU, so sánh chất lượng với chi phí.
- Hỗ trợ tiếng Việt bằng mô hình embedding đa ngôn ngữ.
- Tự động tạo index sau khi backend deploy xong.
- Thêm giám sát và cảnh báo bằng CloudWatch.

## 10. Kết luận

Dự án đã triển khai được một chatbot RAG hoàn chỉnh trên AWS, từ xử lý tài liệu, tìm kiếm, sinh câu trả lời đến đăng nhập, lưu lịch sử và tự động deploy.

Bài học chính là với mô hình nhỏ, chất lượng phụ thuộc nhiều vào cách chuẩn bị dữ liệu và phân chia công việc. Số liệu cần chính xác được tra cứu và so sánh bằng code, còn mô hình ngôn ngữ chỉ đảm nhận phần đọc hiểu và diễn đạt.
