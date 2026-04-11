# 🎯 QUICK REFERENCE - Zeid Bot

## 📌 TÓM TẮT NHANH

**Zeid Bot** = Node.js Bot + Python GUI để quản lý & tự động hóa Zalo

| Aspect | Detail |
|--------|--------|
| **Type** | Zalo Chatbot + Desktop Manager |
| **Languages** | JavaScript (Bot), Python (GUI) |
| **Framework** | Node.js + PyQt6 + ZCA-JS |
| **Status** | ✅ Production Ready (v1.0.8) |
| **Main Features** | Auto-join groups, Send messages, Bulk operations |

---

## 🚀 QUICK START

```bash
# Bot (Node.js)
npm install && npm start

# GUI (Python)
pip install -r requirements-gui.txt && python app.py
```

---

## 📁 FOLDER STRUCTURE

```
core/           → Python services (Account, Group, Message)
ui/             → PyQt6 GUI pages (Dashboard, Groups, Messages)
plugins/        → Bot commands & events
node_bridge/    → Python-to-Node.js bridges
utils/          → Node.js utilities
tests/          → Unit tests
data/           → SQLite database & JSON configs
logs/           → Log files
```

---

## 🎯 MAIN COMPONENTS

### 1. Bot Backend (Node.js)
- **Entry:** `index.js` or `Zeid.js`
- **Config:** `config.yml`
- **Features:** Commands, Events, Scheduling, Database

### 2. GUI Frontend (Python)
- **Entry:** `app.py` → `main_window.py`
- **Main Tab:** "Seeding group" for joining & sending
- **Features:** Dashboard, Logs, Config, Account Management

### 3. Bridges
- **desktop_group_bridge.js** - Join groups + Send messages
- **zca_qr_login_bridge.js** - QR code login

---

## 🔧 RECENT FIXES

✅ **UI Layout** - Fixed "Nhận tin group" panel visibility  
✅ **Join Group API** - Added fallback methods + error handling  
✅ **Send Message** - Added cookie validation + error categorization  
✅ **Error Messages** - Clear + actionable for users  

---

## 💡 KEY FILES TO KNOW

```
app.py                    → Python GUI entry point
main_window.py            → Main window UI
ui/group_tools_page.py    → Join & Send messages UI (⭐ Fixed)
desktop_group_bridge.js   → Join/Send operations (⭐ Fixed)
core/group_service.py     → Group management service
config.yml                → Bot configuration
```

---

## 📊 STATS

| Item | Count |
|------|-------|
| Commands | 44+ |
| Events | 8+ |
| Services | 20+ |
| Tests | 10/10 ✅ |
| Docs | 15+ files |
| Lines | 5,000+ |

---

## 🛠️ COMMON TASKS

### Run Bot
```bash
npm start
```

### Run GUI
```bash
python app.py
```

### Join Group (GUI)
```
Tab "Seeding group" 
→ Paste link in "Tìm link group"
→ Click "Tham gia link đã chọn"
```

### Send Message (GUI)
```
Tab "Seeding group"
→ Select groups (checkboxes)
→ Type message
→ Click "Gửi vào group đã chọn"
```

### View Logs
```bash
tail -f bot.log           # Node.js logs
tail -f logs/desktop_app.log  # Python logs
```

---

## 📞 HELP

- **GitHub:** https://github.com/Shinchan0911/Zeid_Bot
- **Docs:** https://tdung.gitbook.io/zca-js
- **Zalo:** https://zalo.me/g/xwxdtp685

---

**Status:** ✅ Production Ready  
**Version:** v1.0.8-beta
