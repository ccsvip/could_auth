from flask import Flask, request, jsonify
from datetime import datetime
import traceback
from flasgger import Swagger

from config import settings
from database import init_database
from services import DeviceService, LogService, HealthService

app = Flask(__name__)

swagger_config = {
    "headers": [],
    "specs": [
        {
            "endpoint": 'apispec',
            "route": '/apispec.json',
            "rule_filter": lambda rule: True,
            "model_filter": lambda tag: True,
        }
    ],
    "static_url_path": "/flasgger_static",
    "swagger_ui": True,
    "specs_route": "/docs"
}

swagger_template = {
    "info": {
        "title": "数字人设备授权服务器 API",
        "version": "2.0.0",
        "contact": {
            "name": "API Support"
        }
    },
    "securityDefinitions": {
        "BearerAuth": {
            "type": "apiKey",
            "name": "Authorization",
            "in": "header",
            "description": "管理员密钥"
        }
    }
}

swagger = Swagger(app, config=swagger_config, template=swagger_template)

def get_admin_key():
    """从请求头或请求体中获取admin_key"""
    # 优先从Authorization header获取
    auth_header = request.headers.get('Authorization', '')
    if auth_header.startswith('Bearer '):
        return auth_header[7:]  # 去掉 "Bearer " 前缀
    
    # 兼容从请求体获取
    if request.json:
        return request.json.get('admin_key')
    
    # 兼容从查询参数获取
    return request.args.get('admin_key')

@app.errorhandler(Exception)
def handle_error(e):
    traceback.print_exc()
    return jsonify({
        'success': False,
        'message': str(e),
        'type': type(e).__name__
    }), 500

@app.route('/auth/verify', methods=['POST'])
def verify_device():
    """
    设备验证
    验证设备是否在白名单中，通过双层验证（is_enabled + expire_time）后发放Token
    ---
    tags:
      - 客户端接口
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - device_fingerprint
          properties:
            device_fingerprint:
              type: string
              description: 设备指纹
              example: "abc123def456..."
            device_info:
              type: object
              description: 设备详细信息
              properties:
                brand:
                  type: string
                  example: "Xiaomi"
                model:
                  type: string
                  example: "MI 11"
                android_version:
                  type: string
                  example: "13"
    responses:
      200:
        description: 验证成功
        schema:
          type: object
          properties:
            success:
              type: boolean
              example: true
            token:
              type: string
              example: "xxxxx"
            expires_in:
              type: integer
              description: Token有效期(秒)
              example: 2592000
      403:
        description: 验证失败（设备不在白名单/已禁用/已过期）
        schema:
          type: object
          properties:
            success:
              type: boolean
              example: false
            message:
              type: string
              example: "设备不在白名单"
    """
    data = request.json
    device_fingerprint = data.get('device_fingerprint')
    device_info = data.get('device_info', {})
    ip_address = request.remote_addr
    
    if not device_fingerprint:
        return jsonify({'success': False, 'message': '缺少设备指纹'}), 400
    
    success, token, message = DeviceService.verify_and_issue_token(
        device_fingerprint, 
        device_info
    )
    
    LogService.log_auth_event(
        device_fingerprint,
        'verify_success' if success else 'verify_failed',
        success,
        message,
        device_info,
        ip_address
    )
    
    if success:
        return jsonify({
            'success': True,
            'token': token,
            'expires_in': settings.TOKEN_EXPIRE_DAYS * 24 * 3600
        })
    else:
        return jsonify({
            'success': False,
            'message': message
        }), 403

@app.route('/auth/refresh', methods=['POST'])
def refresh_token():
    data = request.json
    device_fingerprint = data.get('device_fingerprint')
    old_token = data.get('token')
    
    new_token = DeviceService.refresh_token(device_fingerprint, old_token)
    
    if new_token:
        return jsonify({
            'success': True,
            'token': new_token,
            'expires_in': settings.TOKEN_EXPIRE_DAYS * 24 * 3600
        })
    
    return jsonify({'success': False, 'message': 'Token无效'}), 401

@app.route('/admin/whitelist/add', methods=['POST'])
def add_to_whitelist():
    """
    添加设备到白名单
    添加新设备或更新已存在设备的信息
    ---
    tags:
      - 管理接口
    security:
      - BearerAuth: []
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - admin_key
            - device_fingerprint
          properties:
            admin_key:
              type: string
              description: 管理员密钥
              example: ""
            device_fingerprint:
              type: string
              description: 设备指纹
              example: "abc123def456..."
            note:
              type: string
              description: 设备备注
              example: "测试设备A - 小米11"
            brand:
              type: string
              description: 设备品牌
              example: "Xiaomi"
            model:
              type: string
              description: 设备型号
              example: "MI 11"
            android_version:
              type: string
              description: Android版本
              example: "13"
            expire_days:
              type: integer
              description: 授权天数，不传或null为永久授权
              example: 365
    responses:
      200:
        description: 添加成功
        schema:
          type: object
          properties:
            success:
              type: boolean
              example: true
            message:
              type: string
              example: "已添加设备到白名单"
            device_fingerprint:
              type: string
            expire_time:
              type: string
              description: 过期时间(ISO格式)，null为永久
              example: "2025-12-31T23:59:59"
      403:
        description: 权限不足
    """
    admin_key = get_admin_key()
    if admin_key != settings.ADMIN_KEY:
        return jsonify({'success': False, 'message': '权限不足'}), 403
    
    data = request.json
    device_fingerprint = data.get('device_fingerprint')
    note = data.get('note', '')
    brand = data.get('brand', '')
    model = data.get('model', '')
    android_version = data.get('android_version', '')
    expire_days = data.get('expire_days')
    
    if not device_fingerprint:
        return jsonify({'success': False, 'message': '设备指纹不能为空'}), 400
    
    result = DeviceService.add_device(
        device_fingerprint,
        note,
        brand,
        model,
        android_version,
        expire_days
    )
    
    LogService.log_admin_action(
        'add_device',
        device_fingerprint,
        {'note': note, 'expire_days': expire_days},
        request.remote_addr
    )
    
    return jsonify({
        'success': True,
        'message': f'已添加设备到白名单',
        'device_fingerprint': device_fingerprint,
        'expire_time': result['expire_time'].isoformat() if result['expire_time'] else None
    })

@app.route('/admin/whitelist/remove', methods=['POST'])
def remove_from_whitelist():
    admin_key = get_admin_key()
    if admin_key != settings.ADMIN_KEY:
        return jsonify({'success': False, 'message': '权限不足'}), 403
    
    data = request.json
    device_fingerprint = data.get('device_fingerprint')
    
    DeviceService.remove_device(device_fingerprint)
    
    LogService.log_admin_action(
        'remove_device',
        device_fingerprint,
        None,
        request.remote_addr
    )
    
    return jsonify({
        'success': True,
        'message': f'已从白名单移除设备',
        'device_fingerprint': device_fingerprint
    })

@app.route('/admin/whitelist/update', methods=['POST'])
def update_whitelist():
    """
    更新设备信息
    支持更新备注、启用状态、过期时间（绝对时间或相对天数）
    ---
    tags:
      - 管理接口
    security:
      - BearerAuth: []
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - admin_key
            - device_fingerprint
          properties:
            admin_key:
              type: string
              description: 管理员密钥
              example: ""
            device_fingerprint:
              type: string
              description: 设备指纹
              example: "abc123def456..."
            device_note:
              type: string
              description: 设备备注
              example: "新备注"
            is_enabled:
              type: boolean
              description: 是否启用（true=启用, false=禁用）
              example: true
            expire_time:
              type: string
              description: 绝对过期时间(ISO格式，空字符串表示永久)，优先于expire_days
              example: "2025-12-31 23:59:59"
            expire_days:
              type: integer
              description: 相对过期天数（从现在开始计算，0表示永久，负数减少时间）
              example: 30
    responses:
      200:
        description: 更新成功
        schema:
          type: object
          properties:
            success:
              type: boolean
              example: true
            message:
              type: string
              example: "设备信息已更新"
      404:
        description: 设备不存在
      403:
        description: 权限不足
    """
    admin_key = get_admin_key()
    if admin_key != settings.ADMIN_KEY:
        return jsonify({'success': False, 'message': '权限不足'}), 403
    
    data = request.json
    if not data:
        return jsonify({'success': False, 'message': '请求体为空或格式错误'}), 400
    
    device_fingerprint = data.get('device_fingerprint')
    
    if not device_fingerprint:
        return jsonify({'success': False, 'message': '缺少设备指纹'}), 400
    
    updates = {}
    if 'device_note' in data:
        updates['device_note'] = data['device_note']
    if 'is_enabled' in data:
        updates['is_enabled'] = data['is_enabled']
    if 'expire_time' in data:
        updates['expire_time'] = data['expire_time']
    if 'expire_days' in data:
        updates['expire_days'] = data['expire_days']
    
    if not updates:
        return jsonify({'success': False, 'message': '没有可更新的字段'}), 400
    
    success = DeviceService.update_device(device_fingerprint, **updates)
    
    if not success:
        return jsonify({'success': False, 'message': '设备不存在'}), 404
    
    LogService.log_admin_action(
        'update_device',
        device_fingerprint,
        updates,
        request.remote_addr
    )
    
    return jsonify({
        'success': True,
        'message': '设备信息已更新'
    })

@app.route('/admin/whitelist/list', methods=['GET'])
def list_whitelist():
    admin_key = get_admin_key()
    if admin_key != settings.ADMIN_KEY:
        return jsonify({'success': False, 'message': '权限不足'}), 403
    
    devices = DeviceService.list_devices()
    
    return jsonify({
        'success': True,
        'devices': devices,
        'count': len(devices)
    })

@app.route('/admin/logs/auth', methods=['GET'])
def get_auth_logs():
    admin_key = get_admin_key()
    if admin_key != settings.ADMIN_KEY:
        return jsonify({'success': False, 'message': '权限不足'}), 403
    
    limit = int(request.args.get('limit', 50))
    action = request.args.get('action', '')
    
    logs = LogService.get_auth_logs(limit, action if action else None)
    
    return jsonify({
        'success': True,
        'logs': logs,
        'count': len(logs)
    })

@app.route('/admin/logs/admin', methods=['GET'])
def get_admin_logs():
    admin_key = get_admin_key()
    if admin_key != settings.ADMIN_KEY:
        return jsonify({'success': False, 'message': '权限不足'}), 403
    
    limit = int(request.args.get('limit', 50))
    
    logs = LogService.get_admin_logs(limit)
    
    return jsonify({
        'success': True,
        'logs': logs,
        'count': len(logs)
    })

@app.route('/health', methods=['GET'])
def health_check():
    """
    健康检查
    检查MySQL数据库连接状态
    ---
    tags:
      - 系统接口
    responses:
      200:
        description: 服务健康
        schema:
          type: object
          properties:
            status:
              type: string
              example: "healthy"
            mysql:
              type: string
              example: "connected"
            timestamp:
              type: string
              example: "2025-12-23T13:00:00"
      500:
        description: 服务不健康（MySQL连接失败）
    """
    status = {
        'status': 'healthy',
        'mysql': 'unknown',
        'timestamp': datetime.now().isoformat()
    }
    
    mysql_status, mysql_error = HealthService.check_mysql()
    status['mysql'] = mysql_status if mysql_status == 'connected' else f'{mysql_status}: {mysql_error}'
    if mysql_status != 'connected':
        status['status'] = 'unhealthy'
    
    http_code = 200 if status['status'] == 'healthy' else 500
    return jsonify(status), http_code

if __name__ == '__main__':
    print("=" * 60)
    print("数字人设备授权服务器 (SQLAlchemy ORM + MySQL)")
    print("=" * 60)
    print(f"启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"监听地址: http://0.0.0.0:{settings.SERVER_PORT}")
    print(f"MySQL: {settings.MYSQL_HOST}:{settings.MYSQL_PORT}/{settings.MYSQL_DATABASE}")
    print(f"健康检查: http://localhost:{settings.SERVER_PORT}/health")
    print(f"API文档: http://localhost:{settings.SERVER_PORT}/docs")
    print(f"[INFO] 访问API文档后点击右上角 'Authorize' 按钮输入: {settings.ADMIN_KEY}")
    print("=" * 60)
    
    mysql_status, mysql_error = HealthService.check_mysql()
    if mysql_status == 'connected':
        print("[OK] MySQL连接成功")
        print("[INFO] 初始化数据库表结构...")
        try:
            init_database()
            print("[OK] 数据库表初始化完成")
        except Exception as e:
            print(f"[WARN] 数据库表初始化警告: {e}")
    else:
        print(f"[ERROR] MySQL连接失败: {mysql_error}")
        print(f"请检查MySQL配置和连接信息")
    
    print("=" * 60)
    app.run(host=settings.SERVER_HOST, port=settings.SERVER_PORT, debug=settings.DEBUG)
