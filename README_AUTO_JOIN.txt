╔════════════════════════════════════════════╗
║      🤖 ZEID BOT - AUTO JOIN ZALO           ║
║      Hướng Dẫn Sử Dụng Toàn Bộ              ║
╚════════════════════════════════════════════╝

📌 TÓM TẮT CHỨC NĂNG
================================================

Bot sẽ TỰ ĐỘNG:
1. ✅ Phát hiện link nhóm Zalo trong tin nhắn
2. ✅ Tham gia vào nhóm đó
3. ✅ Gửi tin nhắn chào từ file noidung.txt
4. ✅ Lưu log tất cả hoạt động join

---

🚀 QUICK START
================================================

BƯỚC 1: Chuẩn bị file nội dung
   📄 File: noidung.txt
   Nội dung mặc định:
   """
   👋 Xin chào mọi người! 
   🤖 Tôi là bot hỗ trợ tự động của nhóm
   ✨ Sẵn sàng phục vụ bạn 24/7
   
   📌 Các lệnh chính:
   • /menu - Xem danh sách lệnh
   • /help [tên lệnh] - Chi tiết lệnh
   • /id - Lấy ID của bạn
   • /money - Kiểm tra tiền
   
   💡 Hãy /menu để bắt đầu!
   """

BƯỚC 2: Chạy bot
   $ npm start

BƯỚC 3: Gửi link trong bất kỳ nhóm nào
   "Mời vào nhóm: https://zalo.me/g/mqhezc750"

BƯỚC 4: Bot tự động join & gửi tin 🎉

---

📋 DANH SÁCH CÁC LỆNH
================================================

1️⃣ /autojoin on
   • Bật chế độ auto-join
   • Bot sẽ tham gia khi thấy link

2️⃣ /autojoin off
   • Tắt chế độ auto-join
   • Bot sẽ KHÔNG join nữa

3️⃣ /autojoin view
   • Xem nội dung tin nhắn hiện tại

4️⃣ /autojoin setnoidung [text]
   • Đặt nội dung tin nhắn mới
   • Ví dụ: /autojoin setnoidung Xin chào!

5️⃣ /autojoin (status)
   • Xem trạng thái auto-join
   • Hiển thị nội dung hiện tại

6️⃣ /joinlog
   • Xem log các nhóm đã join
   • /joinlog clear để xóa log

7️⃣ /extractzalolinks
   • Lấy link từ tin nhắn gần nhất
   • Lưu vào file txt

8️⃣ /viewzalolinks [all|group]
   • Xem danh sách link đã lưu
   • all = tất cả | group = nhóm này

9️⃣ /exportzalolinks [format]
   • Xuất link ra CSV/JSON/TXT
   • format: csv, json, txt

---

🎯 VÍ DỤ THỰC TẾ
================================================

TÌNH HUỐNG 1: Bật auto-join
   Trong nhóm bất kỳ:
   /autojoin on
   
   Bot trả lời:
   ✅ Đã bật chế độ Auto-Join!
   Bot sẽ tự động join nhóm khi thấy link zalo.me/g/xxxxx

---

TÌNH HUỐNG 2: Thay đổi nội dung chào
   /autojoin setnoidung Chào anh em! Tôi là bot của nhóm
   
   Bot trả lời:
   ✅ Đã cập nhật nội dung tin nhắn!
   📝 Nội dung mới:
   Chào anh em! Tôi là bot của nhóm

---

TÌNH HUỐNG 3: Ai gửi link nhóm
   User A: "Join nhóm này: https://zalo.me/g/mqhezc750"
   
   Bot tự động:
   [AUTO-JOIN] Đang tham gia nhóm: https://zalo.me/g/mqhezc750
   [AUTO-JOIN] ✅ Join nhóm thành công
   [AUTO-JOIN] ✅ Gửi tin nhắn thành công
   
   Nhóm mới thấy: Bot vừa join + tin nhắn chào

---

TÌNH HUỐNG 4: Xem log
   /joinlog
   
   Bot trả lời:
   📋 LOG AUTO-JOIN (5 mục)
   
   [1/2/2026 10:30:45] ✅ JOIN: https://zalo.me/g/mqhezc750
   [1/2/2026 10:30:46] ✅ SEND: https://zalo.me/g/mqhezc750 - Message sent
   [1/2/2026 10:32:15] ✅ JOIN: https://zalo.me/g/fntnrz902
   [1/2/2026 10:32:16] ✅ SEND: https://zalo.me/g/fntnrz902 - Message sent
   ...

---

TÌNH HUỐNG 5: Xóa log
   /joinlog clear
   
   Bot trả lời:
   ✅ Đã xóa log join nhóm!

---

📂 CẤU TRÚC THƯ MỤC
================================================

Zeid_Bot-main/
│
├── noidung.txt ........................ File nội dung chào
├── HUONG_DAN_AUTO_JOIN.txt ........... Hướng dẫn chi tiết
│
├── plugins/
│   ├── events/
│   │   ├── autojoinzalo.js .......... Event listener (AUTO)
│   │   ├── autoextractlinks.js ...... Extract link tự động
│   │   └── log.js ................... Log tin nhắn
│   │
│   ├── commands/
│   │   ├── autojoin.js ............. Lệnh quản lý auto-join
│   │   ├── joinlog.js .............. Xem log join
│   │   ├── extractzalolinks.js ...... Extract link thủ công
│   │   ├── viewzalolinks.js ........ Xem link đã lưu
│   │   ├── exportzalolinks.js ....... Export link
│   │   └── ...
│   │
│   ├── autojoin_config.json ........ Config auto-join
│   │
│   ├── join_logs/
│   │   └── autojoin.log ............ Log file
│   │
│   └── links_storage/
│       ├── all_zalo_links.txt ...... Tất cả link
│       ├── group_[id].txt .......... Link theo nhóm
│       └── zalo_links_[time].csv ... Export file
│
└── ...

---

⚙️ CẤU HÌNH
================================================

File: plugins/autojoin_config.json

{
  "enabled": true
}

• enabled: true → Auto-join BẬT
• enabled: false → Auto-join TẮT

Có thể chỉnh trực tiếp hoặc dùng lệnh /autojoin on/off

---

🔒 QUYỀN HẠNC
================================================

Lệnh quản lý (role 2 - Admin):
  • /autojoin on/off/setnoidung
  • /joinlog [clear]
  • /exportzalolinks

Lệnh xem (role 0 - Mọi người):
  • /autojoin view
  • /autojoin (status)
  • /viewzalolinks [all|group]

---

⚠️ LƯU Ý QUAN TRỌNG
================================================

❗ API Limitation:
   zca-js có thể không support joinGroupViaLink
   Nếu gặp lỗi → cần update hoặc dùng API khác

📌 Format Link Hợp Lệ:
   ✅ https://zalo.me/g/mqhezc750
   ✅ https://zalo.me/g/fntnrz902
   ❌ zalo.me/g/xxxxx (thiếu https://)
   ❌ http://zalo.me/g/xxxxx (http thay vì https)

⏱️ Timing:
   • Delay 2 giây giữa join mỗi nhóm
   • Delay 1 giây trước gửi tin
   • Tổng ~3 giây/link

🔍 Regex Pattern:
   https:\/\/zalo\.me\/g\/[a-zA-Z0-9]+

⚠️ Không spam:
   • Tôn trọng luật nhóm
   • Không join quá 10 nhóm/phút
   • Có thể bị block nếu lạm dụng

---

🐛 TROUBLESHOOTING
================================================

❌ Bot không tự động join
✅ Giải pháp:
   1. Kiểm tra: /autojoin status
   2. Link phải có format: https://zalo.me/g/xxxxx
   3. Xem console logs có lỗi gì
   4. Restart: /restart

❌ Bot join nhưng không gửi tin
✅ Giải pháp:
   1. Kiểm tra file noidung.txt
   2. /autojoin view xem nội dung
   3. Bot có quyền gửi trong nhóm?
   4. Xem console error logs

❌ Bot spam quá nhiều
✅ Giải pháp:
   1. Tắt: /autojoin off
   2. Tăng delay trong code
   3. Giới hạn số link/tin

❌ Lỗi "joinGroupViaLink not found"
✅ Giải pháp:
   1. Update zca-js: npm install zca-js@latest
   2. Kiểm tra version
   3. Có thể cần dùng API khác

❌ File noidung.txt không load
✅ Giải pháp:
   1. Kiểm tra tên file (phải đúng chính xác)
   2. Kiểm tra đường dẫn
   3. File phải trong root directory
   4. Encoding UTF-8

---

📊 MONITORING
================================================

Xem hoạt động:
1. Console logs (khi chạy npm start)
2. /joinlog (xem log bot)
3. Folder plugins/join_logs/autojoin.log
4. Folder plugins/links_storage/ (lưu trữ link)

Logs được lưu với timestamp:
   [01/02/2026 10:30:45] ✅ JOIN: https://zalo.me/g/xxxxx

---

🚀 TIPS & TRICKS
================================================

💡 Tip 1: Custom nội dung chào
   /autojoin setnoidung Nội dung tùy chỉnh

💡 Tip 2: Xem tất cả link đã join
   /joinlog

💡 Tip 3: Export link ra Excel
   /exportzalolinks csv
   Rồi mở file CSV bằng Excel

💡 Tip 4: Tìm link trong tin cũ
   /extractzalolinks

💡 Tip 5: Disable tạm thời
   /autojoin off
   Bật lại: /autojoin on

---

📞 SUPPORT
================================================

Nếu gặp vấn đề:
1. Xem console logs
2. Kiểm tra config
3. Restart bot: /restart
4. Xem HUONG_DAN_AUTO_JOIN.txt
5. Check version zca-js

---

✅ CHECKLIST TRƯỚC KHI DÙNG
================================================

□ noidung.txt đã tạo
□ npm install xong
□ npm start chạy thành công
□ /autojoin status hiển thị
□ /autojoin on để bật
□ Thử test với 1 link
□ Kiểm tra xem bot join được không
□ Kiểm tra /joinlog

---

Created: 2026-02-01
Version: 1.0.0
Author: Truon

Chúc bạn sử dụng thành công! 🎉
