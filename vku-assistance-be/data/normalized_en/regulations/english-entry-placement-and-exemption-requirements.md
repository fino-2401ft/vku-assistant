# NORMALIZED AI RAG DATA - NOTICE 4513/ĐHĐN-ĐT
**Issuing authority:** The University of Danang  
**Document number:** 4513/ĐHĐN-ĐT  
**Subject:** English entry proficiency testing, placement and consideration of English course exemptions for the 2014 cohort onwards.

---

## TABLE 1: ENGLISH ENTRY PLACEMENT REGULATIONS

### 1. Markdown Table Format (Merged Cells Flattened)

| Test result (100-point scale) | Registration/Class placement | Required proficiency level | Number of credits | Exemption rules & Course registration |
| :--- | :--- | :---: | :---: | :--- |
| **0 - 34 points** | AV A1 | A1 | 5 | Take preparatory English. |
| **35 - 69 points** | AV A2.1 | A2 | 3 | Take the AV A2.1 course. |
| **70 - 84 points** | AV A2.2 | A2 | 4 | **Exempt from the AV A2.1 course** and awarded **a grade of 10** for the AV A2.1 course. |
| **85 - 100 points** | AV B1.1 | B1 | 7 | **Exempt from the AV A2.1 and AV A2.2 courses**, awarded **a grade of 10** for these courses; Register for **AV B1.1 (intensive)**. |
| **85 - 100 points** | AV B1.2 | B1 | 7 | **Exempt from the AV A2.1 and AV A2.2 courses**, awarded **a grade of 10** for these courses; Register for **AV B1.2 (intensive)**. |

---

### 2. Key-Value Chunk Format (For Vector Search & Semantic Matching)

```yaml
# Chunk 1: Preparatory English (A1)
document_id: "4513/ĐHĐN-ĐT"
category: "English entry placement"
ket_qua_kiem_tra: "0 to 34 points"
lop_duoc_xep: "AV A1"
cap_do_can_dat: "A1"
so_tin_chi: 5
quy_dinh_hoc_tap: "Students take preparatory English."

---
# Chunk 2: English A2.1
document_id: "4513/ĐHĐN-ĐT"
category: "English entry placement"
ket_qua_kiem_tra: "35 to 69 points"
lop_duoc_xep: "AV A2.1"
cap_do_can_dat: "A2"
so_tin_chi: 3
quy_dinh_hoc_tap: "Students register for and take the AV A2.1 course."

---
# Chunk 3: English A2.2 & Exemption from A2.1
document_id: "4513/ĐHĐN-ĐT"
category: "English entry placement"
ket_qua_kiem_tra: "70 to 84 points"
lop_duoc_xep: "AV A2.2"
cap_do_can_dat: "A2"
so_tin_chi: 4
quy_dinh_hoc_tap: "Exempt from the AV A2.1 course and automatically awarded a grade of 10 for AV A2.1. Students take the AV A2.2 course."

---
# Chunk 4: English B1.1 (Exemption from A2.1 & A2.2)
document_id: "4513/ĐHĐN-ĐT"
category: "English entry placement"
ket_qua_kiem_tra: "85 to 100 points"
lop_duoc_xep: "AV B1.1"
cap_do_can_dat: "B1"
so_tin_chi: 7
quy_dinh_hoc_tap: "Exempt from the 2 courses, AV A2.1 and AV A2.2, and awarded a grade of 10 for these 2 courses. Students register for the AV B1.1 course (intensive)."

---
# Chunk 5: English B1.2 (Exemption from A2.1 & A2.2)
document_id: "4513/ĐHĐN-ĐT"
category: "English entry placement"
ket_qua_kiem_tra: "85 to 100 points"
lop_duoc_xep: "AV B1.2"
cap_do_can_dat: "B1"
so_tin_chi: 7
quy_dinh_hoc_tap: "Exempt from the 2 courses, AV A2.1 and AV A2.2, and awarded a grade of 10 for these 2 courses. Students register for the AV B1.2 course (intensive)."
```

---

## TABLE 2: REFERENCE APPENDIX ON INTERNATIONAL ENGLISH CERTIFICATES FOR EXEMPTION CONSIDERATION

### 1. Markdown Table Format (Merged Cells Flattened)

| Vietnamese Foreign Language Proficiency Framework | CEFR level | IELTS | TOEFL PBT | TOEFL CBT | TOEFL iBT | TOEIC | Cambridge | Course exemptions at the University of Danang |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Level 6** | **C2** | $\ge 9.0$ | $\ge 600$ | $\ge 250$ | $\ge 100$ | $\ge 910$ | CPE | **Exempt from course attendance and the B1 graduation proficiency examination** and **awarded a grade of 10** for all English courses. |
| **Level 5** | **C1** | 7.0 / 6.5 / 6.0 | 577 / 550 | 233 / 213 | 95 / 80 | 905 / 850 | CAE | **Exempt from course attendance and the B1 graduation proficiency examination** and **awarded a grade of 10** for all English courses. |
| **Level 4** | **B2** | 5.5 / 5.0 | 527 / 500 | 197 / 173 | 71 / 61 | 845 / 600 | FCE | **Exempt from course attendance and the B1 graduation proficiency examination** and **awarded a grade of 10** for all English courses. |
| **Level 3** | **B1** | 4.5 / 4.0 | 477 / 450 | 153 / 133 | 53 / 45 | 595 / 450 | PET | **Exempt from course attendance and the B1 graduation proficiency examination** and **awarded a grade of 10** for all English courses. |
| **Level 2** | **A2** | 3.5 / 3.0 | < 450 | < 133 | < 45 | 445 / 400 | KET | **Exempt from the AV A2.1 and AV A2.2 courses** and **awarded a grade of 10** for these courses. |
| **Level 1** | **A1** | < 3.0 | - | - | - | < 400 | - | **Not eligible for exemption.** |

*General note:* All international English certificates must be valid within **24 months** from the date of issue to the date of exemption consideration.

---

### 2. Key-Value Chunk Format (For Vector Search & Semantic Matching)

```yaml
# Chunk 6: General certificate requirements
document_id: "4513/ĐHĐN-ĐT"
category: "Certificate validity requirements"
thoi_han_hieu_luc: "24 months from the date of issue to the date of exemption consideration"
pham_vi_ap_dung: "All types of international English certificates (IELTS, TOEIC, TOEFL, Cambridge)"

---
# Chunk 7: Exemptions at Level 3 to Level 6 (Full exemption & a grade of 10)
document_id: "4513/ĐHĐN-ĐT"
category: "International certificate equivalencies"
muc_xet_mien: "Exempt from English course attendance and the B1 graduation proficiency examination, and awarded a grade of 10 for all English courses"
khung_nang_luc: ["Level 3", "Level 4", "Level 5", "Level 6", "B1", "B2", "C1", "C2"]
dieu_kien_ielts: "4.0 or above (4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 9.0)"
dieu_kien_toeic: "450 points or above (450, 595, 600, 845, 850, 905, 910)"
dieu_kien_toefl_ibt: "45 or above (45, 53, 61, 71, 80, 95, 100)"
dieu_kien_toefl_pbt: "450 or above (450, 477, 500, 527, 550, 577, 600)"
dieu_kien_toefl_cbt: "133 or above (133, 153, 173, 197, 213, 233, 250)"
dieu_kien_cambridge: ["PET", "FCE", "CAE", "CPE"]

---
# Chunk 8: Exemptions at Level 2 / A2 (Exemption from A2.1 and A2.2)
document_id: "4513/ĐHĐN-ĐT"
category: "International certificate equivalencies"
muc_xet_mien: "Exempt from the AV A2.1 and AV A2.2 courses and awarded a grade of 10 for these 2 courses"
khung_nang_luc: ["Level 2", "A2"]
dieu_kien_ielts: "3.0 or 3.5"
dieu_kien_toeic: "400 to 445 points"
dieu_kien_toefl_ibt: "Below 45 points (< 45)"
dieu_kien_toefl_pbt: "Below 450 points (< 450)"
dieu_kien_toefl_cbt: "Below 133 points (< 133)"
dieu_kien_cambridge: "KET"

---
# Chunk 9: No exemption (Level 1 / A1)
document_id: "4513/ĐHĐN-ĐT"
category: "International certificate equivalencies"
muc_xet_mien: "No course exemptions"
khung_nang_luc: ["Level 1", "A1"]
dieu_kien_ielts: "Below 3.0 (< 3.0)"
dieu_kien_toeic: "Below 400 points (< 400)"
```