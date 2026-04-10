# 🔧 Fix Lỗi Gửi Tin Vào Group

## 📋 Vấn Đề

**Symptoms:**
- Giao diện nhắn tin group bị lỗi đỏ
- Không gửi được nội dung vào group
- Lỗi: "Cookie không hợp lệ" hoặc "ctx.options.polyfill is not a function"

**Root Cause:**
- Cookie đã **hết hạn** (EXPIRED)
- API Zalo không được khởi tạo đúng
- sendMessage API không khả dụng

---

## ✅ Giải Pháp

### 1️⃣ Re-login (Cách Nhanh Nhất)

**Bước 1:** Xóa cookie cũ
```bash
# Xóa file cookie.json
rm cookie.json

# Hoặc dùng GUI:
# Đăng nhập lại → Settings → Login
```

**Bước 2:** Login lại bằng QR Code
```bash
# Trong GUI:
Accounts tab → QR Login button
```

**Bước 3:** Test lại
```
Tab "Seeding group"
→ Select groups
→ Send message
→ Check activity log
```

---

### 2️⃣ Code Fix (Lâu dài)

File: `desktop_group_bridge.js`

**Thay đổi:**
- ✅ Add API availability check
- ✅ Better error handling
- ✅ Clear error messages
- ✅ Specific error status codes

```javascript
// NEW: Check if sendMessage exists
if (typeof api.sendMessage !== "function") {
  throw new Error("API sendMessage không khả dụng. Kiểm tra Cookie/Login!");
}

// NEW: Better error categorization
if (errorMsg.includes("not found")) {
  errorStatus = "group_not_found";
} else if (errorMsg.includes("permission")) {
  errorStatus = "permission_denied";
} else if (errorMsg.includes("blocked")) {
  errorStatus = "blocked";
}
```

---

## 🔐 Tại Sao Cookie Hết Hạn?

Cookie có một số loại:

| Cookie | Hạn | Status |
|--------|-----|--------|
| `nl_b04af40bb0e193acf8a9877592394ada` | 5 giây | ⏰ Hết |
| `zlogin_session` | 1 giờ | ⏰ Hết |
| `zlogtype` | Đã xóa | ❌ EXPIRED |
| `zpsid` (zaloapp.com) | 1 năm | ⏰ Hết |
| `__zi` | 2 năm | ✅ Still valid |

**Vấn đề:**
Session cookie (`zlogin_session`) hết hạn → API không load → Cannot send

---

## 🚀 Các Bước Chi Tiết

### Cách 1: GUI Login (Đơn Giản)

```
1. Mở app GUI: python app.py
2. Tab "Accounts" (Tài khoản Zalo)
3. Click "QR Login" button
4. Scan QR code bằng Zalo
5. Chờ login thành công
6. Quay lại tab "Seeding group"
7. Test send message
```

### Cách 2: Terminal (Nhanh)

```bash
# 1. Stop bot
npm stop

# 2. Remove old cookie
rm cookie.json

# 3. Start bot
npm start

# 4. Bot sẽ yêu cầu login
# → Scan QR code hoặc nhập account
```

### Cách 3: Account File (Manual)

```bash
# Backup
cp account.json account.json.backup

# Edit account.json:
# {
#   "email": "your@email.com",
#   "password": "your_password"
# }

# Restart
npm start
```

---

## ✨ Code Changes Made

### File: `desktop_group_bridge.js`

**Before:**
```javascript
// ❌ No API check
// ❌ Generic error handling
await api.sendMessage(message, groupId, ThreadType.Group);
```

**After:**
```javascript
// ✅ Check API exists
if (typeof api.sendMessage !== "function") {
  throw new Error("API sendMessage không khả dụng. Kiểm tra Cookie/Login!");
}

// ✅ Validate input
if (!groupId || groupId.trim() === "") {
  results.push({
    status: "invalid_id",
    error: "Group ID trống hoặc không hợp lệ.",
  });
}

// ✅ Better error categorization
if (errorMsg.includes("not found")) {
  errorStatus = "group_not_found";
} else if (errorMsg.includes("permission")) {
  errorStatus = "permission_denied";
} else if (errorMsg.includes("blocked")) {
  errorStatus = "blocked";
}
```

---

## 📊 Troubleshooting

### ❓ Vẫn không gửi được?

**1. Kiểm tra Cookie:**
```bash
# Check cookie.json tồn tại
ls -la cookie.json

# Check file size > 1KB
wc -c cookie.json
```

**2. Kiểm tra Login:**
```
GUI → Tab "Accounts"
→ Xem có profile nào không?
→ Nếu không → Click "QR Login"
```

**3. Kiểm tra Logs:**
```bash
# View bot logs
tail -f bot.log

# View desktop logs
tail -f logs/desktop_app.log
```

**4. Test Manual:**
```bash
# Try send từ terminal
node desktop_group_bridge.js send_group_message
# Input: {"group_ids": ["123456"], "message": "test"}
```

---

## ✅ Verify Fix

Sau khi re-login:

```
✅ Tab "Seeding group" → No error messages
✅ Group table → Groups visible
✅ Message editor → Can type
✅ Send button → Can click
✅ Activity log → Shows "Gửi thành công" (Sent successfully)
```

---

## 🎯 Summary

| Action | Result |
|--------|--------|
| **Delete cookie** | New session |
| **Re-login** | Fresh cookie |
| **Update code** | Better error handling |
| **Test send** | Should work ✅ |

---

## 📞 Support

If still not working:

1. **Check logs:** `tail -f bot.log`
2. **Try QR login:** Accounts tab → QR Login
3. **Report issue:** GitHub Issues or Zalo group
4. **Provide logs:** Paste error messages

---

**Status:** ✅ Ready to Deploy

Generated: 2026-04-10
