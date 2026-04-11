# PyQt6 Desktop Manager

Giao dien nay duoc viet bang PyQt6 de quan ly bot Node.js hien co.

## Cau truc

```text
app.py
main_window.py
botzalo_gui.py
desktop_group_bridge.js
core/
  async_task.py
  config_service.py
  data_service.py
  group_service.py
  integration_service.py
  log_service.py
  process_manager.py
  settings_service.py
  utils.py
  integrations/
    base_adapter.py
    official_oa_adapter.py
    zns_adapter.py
    webhook_adapter.py
    community_zca_adapter.py
ui/
  dashboard_page.py
  log_page.py
  config_page.py
  data_page.py
  group_tools_page.py
  integration_page.py
  settings_page.py
requirements.txt
```

## Tinh nang

- Dashboard: start, stop, restart, kill, uptime, canh bao file thieu
- Process Manager: QProcess, auto restart, exit code, crash reason
- Log Viewer: realtime, filter, clear, export, stderr panel
- Config Editor: form + raw YAML editor
- Data Manager: thong ke file/link/sqlite, backup, cleanup
- Group Tools: tim link nhom, join link da chon, gui tin vao group da chon, load/save `noidung.txt`
- Integration Center: Official OA, Webhook, ZNS, community adapter
- API Explorer: chay adapter action hoac custom request, luu lich su test
- Webhook Monitor: listener local, loc event type, signature pass/fail, export JSON
- Capability Matrix: bang so sanh kha nang official/community
- Settings: project dir, node executable, entry file, dark theme

## Cai dat

```bash
python -m pip install -r requirements.txt
```

## Chay

```bash
python app.py
```

Hoac tren Windows:

```bash
start_gui.bat
```

## Build exe bang PyInstaller

```bash
python -m pip install pyinstaller
pyinstaller --noconfirm --windowed --name ZaloBotManager app.py
```

Neu muon giu icon rieng thi them:

```bash
pyinstaller --noconfirm --windowed --name ZaloBotManager --icon your_icon.ico app.py
```

## Ghi chu

- GUI chi la desktop control panel, khong rewrite bot sang Python.
- Logic bot van nam trong `index.js`, `Zeid.js` va cac plugin JS.
- Settings GUI duoc luu trong `desktop_manager_settings.json`.
- Cau hinh integration duoc luu trong `desktop_integration_settings.json`.
- Tinh nang Group Tools goi `desktop_group_bridge.js`, dung chinh session/cookie hien co cua bot Node.js de join link va gui tin group.
- API chinh thuc uu tien trong giao dien:
  - `https://oa.zalo.me/home/resources/library/tinh-nang-mo-rong-nang-cap-zalo-oa_2410156908111809541`
  - `https://openapi.zalo.me/v3.0/oa/getoa`
  - `https://openapi.zalo.me/v3.0/oa/message/cs`
  - `https://openapi.zalo.me/v2.0/oa/listrecentchat`
  - `https://openapi.zalo.me/v2.0/oa/upload/file`
  - `https://oauth.zaloapp.com/v4/oa/access_token`
  - `https://business.openapi.zalo.me/message/template`
- Nguon cong dong tham khao:
  - `https://github.com/RFS-ADRENO/zca-js`
  - `https://github.com/anhtai1907/n8n-nodes-zalo`
- Verify webhook signature hien tai dung co che HMAC SHA-256 theo secret key cau hinh. Truoc khi dua production, nen doi chieu lai voi tai lieu webhook Zalo dang ap dung cho OA/ZNS cua ban.
