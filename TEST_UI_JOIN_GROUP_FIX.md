# 🧪 Hướng Dẫn Test Fix

## 📌 Test 1: UI Layout - Phần "Nhận tin group" hiển thị đúng

### Bước:
1. Mở GUI app: `python app.py`
2. Bấm vào tab "Seeding group"
3. Click "Lam moi" để load groups

### Kết Quả Mong Muốn ✅
- [x] Phần trái (Tìm link group) hiển thị rõ
- [x] Phần phải (Nhận tin group) hiển thị rõ (không bị che)
- [x] Có thể nhìn rõ table group
- [x] Có thể nhìn rõ message editor
- [x] Buttons: Load / Save / Gửi hiển thị rõ

### Khi nào OK:
Khi cạnh phải không bị che mất, tất cả elements hiển thị bình thường

---

## 📌 Test 2: Join Group - Xử lý lỗi tốt hơn

### Chuẩn Bị:
```bash
# Chuẩn bị file link
echo "https://zalo.me/g/xxxxxxxxx" > linknhom.txt

# Hoặc dùng GUI: nhập link vào "Tìm link group"
```

### Bước Test:
1. Mở GUI → Tab "Seeding group"
2. Tab "Tìm link group"
3. Paste link Zalo vào Search hoặc file linknhom.txt
4. Click "Tham gia link đã chọn"
5. Xem Nhat ky thao tac

### Kết Quả Mong Muốn ✅

**Trường hợp 1: Join thành công**
```
✅ Success: https://zalo.me/g/xxxxx
Status: joined
GroupId: 1234567890
```

**Trường hợp 2: Đã là thành viên**
```
✅ Success: https://zalo.me/g/xxxxx
Status: already_member
GroupId: 1234567890
```

**Trường hợp 3: Chờ duyệt**
```
✅ Success: https://zalo.me/g/xxxxx
Status: pending
GroupId: 1234567890
Error: Yeu cau tham gia dang cho duyet
```

**Trường hợp 4: Lỗi**
```
❌ Error: https://zalo.me/g/xxxxx
Status: error
Error: API khong ho tro join. Cap nhat zca-js!
(hoặc error message rõ ràng khác)
```

### ❌ Lỗi Cũ (Không Nên Thấy):
```
❌ Error: exceptions.polyFill is not a function
❌ Error: Cannot read property 'joinGroupLink' of undefined
```

---

## 📌 Test 3: Gửi tin vào Group

### Bước:
1. Tab "Seeding group"
2. Chọn 1-2 groups trong bảng (check checkbox)
3. Nhập nội dung vào "Noi dung gui group"
4. Click "Gửi vào group đã chọn"
5. Xem status

### Kết Quả Mong Muốn ✅
- [x] Status hiển thị: "Đang gửi tin vào các group đã chọn..."
- [x] Kết quả từng group: ✅ Success | ❌ Error
- [x] Summary: "Gửi thành công: N, Lỗi: M"
- [x] Activity log hiển thị đầy đủ

---

## 📌 Test 4: Load/Save Nội Dung

### Bước:
1. Tab "Noi dung gui group"
2. Click "Load noidung.txt"
3. Chỉnh sửa nội dung
4. Click "Save noidung.txt"
5. Refresh và kiểm tra

### Kết Quả Mong Muốn ✅
- [x] Load hiển thị content: "Da tai noidung.txt."
- [x] Save hiển thị success: "Da luu noidung.txt."
- [x] Khi load lại vẫn hiển thị nội dung đã save

---

## 🐛 Debug Info

### Kiểm tra Log

**Python GUI Log:**
```bash
tail -f logs/desktop_app.log
```

**Bot Log:**
```bash
tail -f bot.log
```

### Khi có lỗi, kiểm tra:
1. `desktop_app.log` → Error từ Python GUI
2. `bot.log` → Error từ Node.js bot
3. `data/desktop_audit.sqlite3` → Audit trail

---

## ✅ Checklist Pass

- [ ] UI Layout: Nhận tin group không bị che
- [ ] Join Group: Error handling hoạt động
- [ ] Join Success: Hiển thị status rõ ràng
- [ ] Join Error: Message error rõ ràng (không có polyFill)
- [ ] Load Template: Hiển thị success
- [ ] Save Template: Hiển thị success
- [ ] Send Message: Kết quả từng group hiển thị
- [ ] Activity Log: Đầy đủ thông tin

---

## 🚀 Cách Báo Lỗi

Nếu test và phát hiện lỗi:

1. Lấy thông tin:
   ```bash
   # Logs
   cat logs/desktop_app.log
   cat bot.log
   
   # File config
   cat config.yml
   ```

2. Mô tả lỗi:
   - Bước nào xảy ra
   - Error message
   - Log content

3. Gửi issue:
   - GitHub: https://github.com/Shinchan0911/Zeid_Bot/issues
   - Zalo Group: https://zalo.me/g/xwxdtp685

---

**Test Date:** 2026-04-10
**Version:** v1.0.8-beta
**Status:** Ready for QA
