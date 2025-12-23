# 快速开始指南

## 5分钟快速部署

### 1. 准备环境

```bash
# 确保已安装
python --version  # Python 3.8+
mysql --version   # MySQL 5.7+
```

### 2. 配置 .env 文件

```bash
# 复制配置模板
cp .env.example .env

# 编辑配置文件
nano .env
```

**最少需要修改的配置**：
```ini
# .env
MYSQL_PASSWORD=你的MySQL密码
ADMIN_KEY=修改为强密码
SECRET_KEY=修改为强随机字符串
```

**生成安全密钥**：
```bash
# 生成SECRET_KEY
python -c "import secrets; print('SECRET_KEY=' + secrets.token_hex(32))"

# 生成ADMIN_KEY
python -c "import secrets; print('ADMIN_KEY=' + secrets.token_urlsafe(24))"
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

### 4. 启动服务

```bash
python server.py
```

看到以下输出表示启动成功：
```
============================================================
数字人设备授权服务器 (SQLAlchemy ORM)
============================================================
启动时间: 2025-12-23 11:00:00
监听地址: http://0.0.0.0:5000
MySQL: localhost:3306/device_auth
健康检查: http://localhost:5000/health
API文档: http://localhost:5000/docs
============================================================
[OK] 数据库已自动创建
[OK] MySQL连接成功 (版本: 8.0.35)
============================================================
```

### 5. 验证服务

```bash
# 健康检查
curl http://localhost:5000/health
```

**访问API文档**：
1. 浏览器打开 `http://localhost:5000/docs`
2. 点击页面右上角的 🔒 **Authorize** 按钮
3. 输入您的 `admin_key`（在 `.env` 中配置的值）
4. 点击 **Authorize** 确认
5. 现在可以在界面中直接测试所有API接口

## 配置说明

### .env 配置项详解

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `SECRET_KEY` | string | - | Token签名密钥，生产环境**必须修改** |
| `ADMIN_KEY` | string | - | 管理接口密钥，生产环境**必须修改** |
| `MYSQL_HOST` | string | localhost | MySQL主机地址 |
| `MYSQL_PORT` | int | 3306 | MySQL端口 |
| `MYSQL_USER` | string | root | MySQL用户名 |
| `MYSQL_PASSWORD` | string | root | MySQL密码，**必须修改** |
| `MYSQL_DATABASE` | string | device_auth | 数据库名 |
| `TOKEN_EXPIRE_DAYS` | int | 30 | Token过期天数（1-3650） |
| `SERVER_HOST` | string | 0.0.0.0 | 服务器监听地址 |
| `SERVER_PORT` | int | 5000 | 服务器监听端口 |
| `DEBUG` | bool | false | 调试模式 |
| `LOG_LEVEL` | string | INFO | 日志级别 |

### 验证配置是否生效

```bash
# 查看当前配置（敏感信息已隐藏）
python config.py
```

输出示例：
```
============================================================
当前配置（Configuration）
============================================================
SECRET_KEY: ******************** (已隐藏)
ADMIN_KEY: ******************** (已隐藏)
MYSQL_HOST: localhost
MYSQL_PORT: 3306
MYSQL_USER: root
MYSQL_PASSWORD: ********** (已隐藏)
MYSQL_DATABASE: device_auth
TOKEN_EXPIRE_DAYS: 30
SERVER_HOST: 0.0.0.0
SERVER_PORT: 5000
DEBUG: False
LOG_LEVEL: INFO
============================================================
```

## 常见问题

### Q1: 修改 .env 后需要重启服务吗？
**A**: 是的，`.env` 在服务启动时加载，修改后需要重启。

### Q2: .env 文件会被提交到Git吗？
**A**: 不会，`.env` 已被 `.gitignore` 忽略，只有 `.env.example` 会被提交。

### Q3: 如何在Docker中使用 .env？
**A**: 
```bash
# docker-compose.yml
services:
  auth-server:
    image: auth-server
    env_file:
      - .env
```

### Q4: 配置优先级是什么？
**A**: 环境变量 > .env文件 > 默认值

例如：
```bash
# .env 中设置
MYSQL_PORT=3306

# 环境变量覆盖（优先级更高）
export MYSQL_PORT=3307

# 最终使用 3307
```

### Q5: 如何使用不同的配置文件？
**A**:
```bash
# 使用自定义 .env 文件
export ENV_FILE=.env.production
python server.py

# 或修改 config.py 中的 env_file 参数
```

## 下一步

1. 查看 [README.md](README.md) 了解完整功能
2. 使用 MySQL 客户端添加第一个授权设备
3. 测试 Android 客户端连接

## 安全提醒

⚠️ **生产环境部署前必须做**：
1. ✅ 修改 `SECRET_KEY` 为强随机字符串
2. ✅ 修改 `ADMIN_KEY` 为强密码
3. ✅ 修改 MySQL root 密码
4. ✅ 使用 Nginx/Gunicorn 部署，不要直接暴露Flask
5. ✅ 启用HTTPS（通过Nginx配置SSL证书）
6. ✅ 定期备份MySQL数据库
