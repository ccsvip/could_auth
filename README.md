# 数字人设备授权服务器 (SQLAlchemy ORM)

基于 **Flask + SQLAlchemy + MySQL** 的设备白名单授权系统

## 核心特性

- **SQLAlchemy ORM**: 自动创建数据库和表结构，无需手动初始化
- **单表设计**: 简化架构，`devices` 表包含所有设备信息和授权控制
- **双层验证**: `is_enabled` 开关 + `expire_time` 过期时间
- **三层架构**: Presentation (Flask路由) → Business (Service) → Data Access (ORM)
- **类型安全**: Pydantic配置管理，自动验证配置类型
- **API文档**: 内置Swagger UI文档界面 (`/docs`)

---

## 环境要求

- Python 3.8+
- MySQL 5.7+ / MariaDB 10.3+

---

## 安装步骤

### 1. 安装 MySQL

```bash
# Ubuntu/Debian
sudo apt install mysql-server

# CentOS/RHEL
sudo yum install mysql-server

# Windows/Mac
# 下载安装包：https://dev.mysql.com/downloads/mysql/

# Docker方式
docker run -d \
  --name mysql-auth \
  -e MYSQL_ROOT_PASSWORD=root \
  -p 3306:3306 \
  mysql:8.0
```

### 2. 配置环境变量

**方式A：使用 `.env` 文件（推荐）**

```bash
# 复制配置模板
cp .env.example .env

# 编辑 .env 文件，修改配置
nano .env
```

`.env` 配置示例：
```ini
# 安全密钥
SECRET_KEY=your-random-secret-key-here
ADMIN_KEY=your-admin-key-here

# MySQL配置
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_mysql_password
MYSQL_DATABASE=device_auth

# 业务配置
TOKEN_EXPIRE_DAYS=30

# 服务器配置
SERVER_HOST=0.0.0.0
SERVER_PORT=5000
DEBUG=false
LOG_LEVEL=INFO
```

**方式B：使用环境变量**

```bash
export MYSQL_PASSWORD=your_password
export ADMIN_KEY=your-admin-key
export SECRET_KEY=your-secret-key
```

**验证配置**：
```bash
python config.py
```
将显示当前加载的所有配置（敏感信息已隐藏）。

### 3. 安装 Python 依赖

```bash
pip install -r requirements.txt
```

依赖包：
- `flask` - Web框架
- `werkzeug` - WSGI工具库
- `sqlalchemy` - ORM框架
- `pymysql` - MySQL客户端
- `pydantic` - 数据验证
- `pydantic-settings` - 配置管理
- `python-dotenv` - .env文件支持
- `flasgger` - Swagger UI文档生成

### 4. 启动服务器

```bash
python server.py
```

服务器将在 `http://0.0.0.0:5000` 启动，启动时会：
- 自动创建数据库（如果不存在）
- 自动创建所有表结构（基于SQLAlchemy模型）
- 检测MySQL连接状态
- 提供受保护的API文档界面

**访问API文档**：
1. 浏览器打开：`http://localhost:5000/docs`
2. 点击右上角 🔒 **Authorize** 按钮
3. 在弹出窗口的 **value** 字段中输入您的 `admin_key`
4. 点击 **Authorize** 确认
5. 现在可以直接在界面中测试所有管理接口

**数据库表结构**（自动创建）：
- `devices`: 设备管理（指纹、备注、品牌型号、授权控制、Token信息）
- `auth_logs`: 验证日志（成功/失败记录、设备信息、IP）
- `admin_logs`: 管理员操作日志

---

## API接口

**在线文档**：访问 `http://localhost:5000/docs` 查看完整的Swagger UI交互式文档。点击右上角 **Authorize** 按钮输入 `admin_key` 后即可测试所有接口。

**安全提示**：管理接口支持两种认证方式：
- **请求头认证**（推荐用于Swagger UI）：`Authorization: Bearer your_admin_key`
- **请求体认证**（向后兼容）：在JSON中包含 `admin_key` 字段

---

### **客户端接口**

#### 1. 设备验证
**POST** `/auth/verify`

```json
{
  "device_fingerprint": "abc123...",
  "device_info": {
    "brand": "Xiaomi",
    "model": "MI 11",
    "android_version": "13"
  }
}
```

**响应**:
```json
{
  "success": true,
  "token": "xxxxx",
  "expires_in": 2592000
}
```

#### 2. Token刷新
**POST** `/auth/refresh`

```json
{
  "device_fingerprint": "abc123...",
  "token": "old_token"
}
```

---

### **管理接口**

#### 3. 添加设备到白名单
**POST** `/admin/whitelist/add`

```bash
curl -X POST http://localhost:5000/admin/whitelist/add \
  -H "Content-Type: application/json" \
  -d '{
    "admin_key": "admin-digital-human-2025",
    "device_fingerprint": "设备指纹",
    "note": "设备A - 小米11",
    "brand": "Xiaomi",
    "model": "MI 11",
    "android_version": "13",
    "expire_days": 365
  }'
```

**参数说明**：
- `expire_days`: 授权天数，不传或传null为永久授权

#### 4. 更新设备信息
**POST** `/admin/whitelist/update`

```bash
# 修改备注
curl -X POST http://localhost:5000/admin/whitelist/update \
  -H "Content-Type: application/json" \
  -d '{
    "admin_key": "admin-digital-human-2025",
    "device_fingerprint": "xxx",
    "device_note": "新备注"
  }'

# 禁用设备
curl -X POST http://localhost:5000/admin/whitelist/update \
  -H "Content-Type: application/json" \
  -d '{
    "admin_key": "admin-digital-human-2025",
    "device_fingerprint": "xxx",
    "is_enabled": 0
  }'

# 延长授权30天
curl -X POST http://localhost:5000/admin/whitelist/update \
  -H "Content-Type: application/json" \
  -d '{
    "admin_key": "admin-digital-human-2025",
    "device_fingerprint": "xxx",
    "expire_days": 30
  }'
```

#### 5. 查看白名单
**GET** `/admin/whitelist/list?admin_key=admin-digital-human-2025`

```bash
curl "http://localhost:5000/admin/whitelist/list?admin_key=admin-digital-human-2025" | python -m json.tool
```

返回设备详细信息（包含Token状态、过期时间等）

#### 6. 移除设备
**POST** `/admin/whitelist/remove`

```bash
curl -X POST http://localhost:5000/admin/whitelist/remove \
  -H "Content-Type: application/json" \
  -d '{
    "admin_key": "admin-digital-human-2025",
    "device_fingerprint": "xxx"
  }'
```

#### 7. 查看验证日志
**GET** `/admin/logs/auth?admin_key=xxx&limit=50&action=verify_failed`

```bash
# 查看所有验证日志
curl "http://localhost:5000/admin/logs/auth?admin_key=admin-digital-human-2025&limit=100"

# 只看失败日志
curl "http://localhost:5000/admin/logs/auth?admin_key=admin-digital-human-2025&action=verify_failed"
```

#### 8. 查看管理员操作日志
**GET** `/admin/logs/admin?admin_key=xxx&limit=50`

```bash
curl "http://localhost:5000/admin/logs/admin?admin_key=admin-digital-human-2025"
```

#### 9. 健康检查
**GET** `/health`

```bash
curl http://localhost:5000/health
```

返回MySQL和Redis连接状态

---

## 使用流程

### **1. 首次添加设备**

① 在Android应用中获取设备指纹（启动时Logcat会输出）

```
I/DeviceFingerprint: Generated fingerprint: abc123def456...
```

② 通过API或MySQL客户端添加到白名单

**方式A：使用API**
```bash
curl -X POST http://your-server:5000/admin/whitelist/add \
  -H "Content-Type: application/json" \
  -d '{
    "admin_key": "admin-digital-human-2025",
    "device_fingerprint": "abc123def456...",
    "note": "测试设备A",
    "expire_days": 365
  }'
```

**方式B：使用MySQL客户端（推荐）**
```sql
-- 连接数据库
mysql -u root -p device_auth

-- 添加设备（永久授权）
INSERT INTO devices 
(device_fingerprint, device_note, brand, model, is_enabled) 
VALUES 
('abc123def456...', '测试设备A', 'Xiaomi', 'MI 11', 1);

-- 添加设备（带过期时间）
INSERT INTO devices 
(device_fingerprint, device_note, brand, model, is_enabled, expire_time) 
VALUES 
('def456abc123...', '测试设备B', 'Samsung', 'S23', 1, DATE_ADD(NOW(), INTERVAL 365 DAY));

-- 查看所有设备
SELECT * FROM devices;

-- 禁用设备（立即生效）
UPDATE devices SET is_enabled = 0 WHERE device_fingerprint = 'abc123def456...';

-- 启用设备
UPDATE devices SET is_enabled = 1 WHERE device_fingerprint = 'abc123def456...';

-- 延长授权
UPDATE devices 
SET expire_time = DATE_ADD(NOW(), INTERVAL 90 DAY) 
WHERE device_fingerprint = 'abc123def456...';

-- 设置为永久授权
UPDATE devices 
SET expire_time = NULL 
WHERE device_fingerprint = 'abc123def456...';
```

③ 重启应用，验证通过

---

### **2. MySQL客户端管理（推荐）**

使用 **Navicat**、**DBeaver**、**phpMyAdmin** 等工具连接MySQL：

- **主机**: `your-server-ip`
- **端口**: `3306`
- **用户**: `root`
- **密码**: 你的MySQL密码
- **数据库**: `device_auth`

**常用操作**：

```sql
-- 查看所有授权设备及状态
SELECT 
    device_fingerprint,
    device_note,
    brand,
    model,
    is_enabled,
    expire_time,
    last_used_at,
    CASE 
        WHEN is_enabled = 0 THEN '已禁用'
        WHEN expire_time IS NULL THEN '永久授权'
        WHEN expire_time < NOW() THEN '已过期'
        ELSE CONCAT('剩余', DATEDIFF(expire_time, NOW()), '天')
    END AS status
FROM devices
ORDER BY created_at DESC;

-- 查看最近50条验证日志（包含失败尝试）
SELECT 
    device_fingerprint,
    action,
    CASE result WHEN 1 THEN '成功' ELSE '失败' END AS result,
    message,
    ip_address,
    created_at
FROM auth_logs
ORDER BY created_at DESC
LIMIT 50;

-- 统计各设备验证次数
SELECT 
    device_fingerprint,
    COUNT(*) AS total_count,
    SUM(result) AS success_count,
    COUNT(*) - SUM(result) AS failed_count
FROM auth_logs
GROUP BY device_fingerprint
ORDER BY total_count DESC;

-- 批量延长所有启用设备的授权
UPDATE devices 
SET expire_time = DATE_ADD(NOW(), INTERVAL 365 DAY)
WHERE is_enabled = 1;

-- 查看有Token的设备
SELECT 
    device_fingerprint,
    device_note,
    token,
    last_used_at
FROM devices
WHERE token IS NOT NULL
ORDER BY last_used_at DESC;
```

---

## 架构说明

### **三层架构**

```
┌──────────────────────────────────────────┐
│         Presentation Layer               │
│         (server.py - Flask路由)          │
└─────────────────┬────────────────────────┘
                  │ Flask Routes
                  ▼
┌──────────────────────────────────────────┐
│         Business Layer                   │
│    (services.py - 业务逻辑服务)            │
│  - DeviceService (设备管理+Token验证)      │
│  - LogService (日志记录)                  │
│  - HealthService (健康检查)               │
└─────────────────┬────────────────────────┘
                  │ SQLAlchemy Session
                  ▼
┌──────────────────────────────────────────┐
│         Data Access Layer                │
│    (database.py + models.py)             │
│  - Session管理 (get_db_session)          │
│  - ORM模型 (Device, AuthLog, AdminLog)   │
└─────────────────┬────────────────────────┘
                  │
                  ▼
           ┌──────────────┐
           │    MySQL     │
           │  (持久化存储)  │
           └──────────────┘
```

### **设备验证流程**

```
1. Android客户端发送 device_fingerprint
2. DeviceService.verify_and_issue_token()
   ├─ 查询devices表
   ├─ 检查 is_enabled (立即禁用开关)
   ├─ 检查 expire_time (过期时间验证)
   ├─ 生成/更新Token
   └─ 记录last_used_at
3. LogService.log_auth_event() 记录日志
4. 返回Token给客户端
```

### **双层授权控制**

- **is_enabled**: 布尔开关，立即启用/禁用设备（优先级最高）
- **expire_time**: 过期时间，NULL=永久授权，设置时间=定时过期

### **性能优化**

- 连接池：自动管理数据库连接，避免资源泄漏
- 索引优化：device_fingerprint (主键)、is_enabled、expire_time 已建立索引
- 事务管理：使用context manager自动提交/回滚

---

## 安全配置

### 1. 修改密钥

**推荐方式：编辑 `.env` 文件**

```bash
# .env
SECRET_KEY=生成的强随机字符串（至少32位）
ADMIN_KEY=生成的强密码（至少16位）
```

**生成随机密钥**：
```bash
# 使用Python生成随机密钥
python -c "import secrets; print(secrets.token_hex(32))"

# 或使用openssl
openssl rand -hex 32
```

**环境变量方式（适用于Docker/CI/CD）**：
```bash
export SECRET_KEY="xxx"
export ADMIN_KEY="xxx"
```

### 2. 配置管理优势

使用 **pydantic-settings** 的优势：
- ✅ **类型安全**: 自动验证配置类型（int/bool/str）
- ✅ **默认值**: 未配置时使用合理默认值
- ✅ **验证规则**: 如 `TOKEN_EXPIRE_DAYS` 限制在1-3650天
- ✅ **多来源**: 支持 `.env` 文件 + 环境变量
- ✅ **IDE支持**: 配置字段自动补全
- ✅ **文档化**: Field描述自动生成文档

查看当前配置：
```bash
python config.py
```

### 3. 生产环境部署

```bash
# 安装Gunicorn
pip install gunicorn

# 启动（4个worker进程）
gunicorn -w 4 -b 0.0.0.0:5000 server:app

# 使用systemd管理
sudo nano /etc/systemd/system/device-auth.service
```

`device-auth.service` 示例：
```ini
[Unit]
Description=Device Auth Server
After=network.target mysql.service

[Service]
User=www-data
WorkingDirectory=/path/to/backend
Environment="MYSQL_PASSWORD=your_password"
ExecStart=/usr/bin/gunicorn -w 4 -b 0.0.0.0:5000 server:app

[Install]
WantedBy=multi-user.target
```

启动服务：
```bash
sudo systemctl enable device-auth
sudo systemctl start device-auth
```

### 4. Nginx反向代理

```nginx
server {
    listen 80;
    server_name auth.yourdomain.com;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

---

## 故障排查

### MySQL连接失败

```bash
# 检查MySQL是否运行
sudo systemctl status mysql

# 测试连接
mysql -h localhost -u root -p

# 查看错误日志
sudo tail -f /var/log/mysql/error.log
```

### 查看服务器日志

```bash
# 实时查看
tail -f /var/log/device-auth.log

# 查看MySQL慢查询
SELECT * FROM auth_logs WHERE created_at < DATE_SUB(NOW(), INTERVAL 1 HOUR);
```

---

## 数据备份

### MySQL备份

```bash
# 备份整个数据库
mysqldump -u root -p device_auth > backup_$(date +%Y%m%d).sql

# 恢复备份
mysql -u root -p device_auth < backup_20250101.sql

# 定时备份（crontab）
0 2 * * * mysqldump -u root -pYourPassword device_auth > /backup/device_auth_$(date +\%Y\%m\%d).sql
```

---

## License

Internal use only
