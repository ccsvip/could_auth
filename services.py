import hashlib
import json
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Tuple
from sqlalchemy import desc, text

from config import settings
from database import get_db_session
from models import Device, AuthLog, AdminLog

class DeviceService:
    
    @staticmethod
    def generate_token(device_fingerprint: str) -> str:
        timestamp = datetime.now().isoformat()
        raw = f"{device_fingerprint}:{timestamp}:{settings.SECRET_KEY}"
        return hashlib.sha256(raw.encode()).hexdigest()
    
    @staticmethod
    def verify_and_issue_token(device_fingerprint: str, device_info: Optional[Dict] = None) -> Tuple[bool, Optional[str], str]:
        with get_db_session() as session:
            device = session.query(Device).filter_by(
                device_fingerprint=device_fingerprint
            ).first()
            
            if not device:
                return False, None, "设备不在白名单"
            
            if not device.is_enabled:
                return False, None, "设备已禁用"
            
            if device.expire_time and datetime.now() > device.expire_time:
                return False, None, f"设备授权已过期 (过期时间: {device.expire_time}, 当前时间: {datetime.now().replace(microsecond=0)})"
            
            token = DeviceService.generate_token(device_fingerprint)
            
            device.token = token
            device.last_used_at = datetime.now()
            
            session.flush()
            
            return True, token, "验证成功"
    
    @staticmethod
    def refresh_token(device_fingerprint: str, old_token: str) -> Optional[str]:
        with get_db_session() as session:
            device = session.query(Device).filter_by(
                device_fingerprint=device_fingerprint,
                token=old_token
            ).first()
            
            if not device:
                return None
            
            new_token = DeviceService.generate_token(device_fingerprint)
            
            device.token = new_token
            device.last_used_at = datetime.now()
            
            return new_token
    
    @staticmethod
    def add_device(
        device_fingerprint: str,
        note: str = '',
        brand: str = '',
        model: str = '',
        android_version: str = '',
        expire_days: Optional[int] = None
    ) -> Dict:
        expire_time = None
        if expire_days:
            expire_time = datetime.now() + timedelta(days=expire_days)
        
        with get_db_session() as session:
            device = session.query(Device).filter_by(
                device_fingerprint=device_fingerprint
            ).first()
            
            if device:
                device.device_note = note
                device.brand = brand
                device.model = model
                device.android_version = android_version
                device.expire_time = expire_time
                device.is_enabled = True
            else:
                device = Device(
                    device_fingerprint=device_fingerprint,
                    device_note=note,
                    brand=brand,
                    model=model,
                    android_version=android_version,
                    expire_time=expire_time
                )
                session.add(device)
            
            session.flush()
            result = {
                'device_fingerprint': device.device_fingerprint,
                'expire_time': device.expire_time
            }
        
        return result
    
    @staticmethod
    def remove_device(device_fingerprint: str) -> bool:
        with get_db_session() as session:
            deleted = session.query(Device).filter_by(
                device_fingerprint=device_fingerprint
            ).delete()
        
        return deleted > 0
    
    @staticmethod
    def update_device(
        device_fingerprint: str,
        device_note: Optional[str] = None,
        is_enabled: Optional[bool] = None,
        expire_days: Optional[int] = None,
        expire_time: Optional[str] = None
    ) -> bool:
        with get_db_session() as session:
            device = session.query(Device).filter_by(
                device_fingerprint=device_fingerprint
            ).first()
            
            if not device:
                return False
            
            if device_note is not None:
                device.device_note = device_note
            
            if is_enabled is not None:
                device.is_enabled = is_enabled
            
            if expire_time is not None:
                if expire_time == '':
                    device.expire_time = None
                else:
                    device.expire_time = datetime.fromisoformat(expire_time)
            elif expire_days is not None:
                if expire_days == 0:
                    device.expire_time = None
                else:
                    device.expire_time = datetime.now() + timedelta(days=expire_days)
        
        return True
    
    @staticmethod
    def list_devices() -> List[Dict]:
        with get_db_session() as session:
            devices = session.query(Device).order_by(
                desc(Device.created_at)
            ).all()
            
            result = []
            for device in devices:
                device_dict = {
                    'device_fingerprint': device.device_fingerprint,
                    'device_note': device.device_note,
                    'brand': device.brand,
                    'model': device.model,
                    'android_version': device.android_version,
                    'is_enabled': device.is_enabled,
                    'expire_time': device.expire_time.isoformat() if device.expire_time else None,
                    'token': device.token,
                    'token_created_at': device.token_created_at.isoformat() if device.token_created_at else None,
                    'token_expires_at': device.token_expires_at.isoformat() if device.token_expires_at else None,
                    'last_used_at': device.last_used_at.isoformat() if device.last_used_at else None,
                    'created_at': device.created_at.isoformat(),
                    'updated_at': device.updated_at.isoformat()
                }
                result.append(device_dict)
            
            return result


class LogService:
    
    @staticmethod
    def log_auth_event(
        device_fingerprint: str,
        action: str,
        result: bool,
        message: str = '',
        device_info: Optional[Dict] = None,
        ip_address: str = ''
    ):
        with get_db_session() as session:
            log = AuthLog(
                device_fingerprint=device_fingerprint,
                action=action,
                result=result,
                message=message,
                device_info=json.dumps(device_info) if device_info else None,
                ip_address=ip_address
            )
            session.add(log)
    
    @staticmethod
    def log_admin_action(
        action: str,
        device_fingerprint: str = '',
        details: Optional[Dict] = None,
        ip_address: str = ''
    ):
        with get_db_session() as session:
            log = AdminLog(
                action=action,
                device_fingerprint=device_fingerprint,
                details=json.dumps(details) if details else None,
                ip_address=ip_address
            )
            session.add(log)
    
    @staticmethod
    def get_auth_logs(limit: int = 50, action: Optional[str] = None) -> List[Dict]:
        with get_db_session() as session:
            query = session.query(AuthLog)
            
            if action:
                query = query.filter_by(action=action)
            
            logs = query.order_by(desc(AuthLog.created_at)).limit(limit).all()
            
            result = []
            for log in logs:
                log_dict = {
                    'id': log.id,
                    'device_fingerprint': log.device_fingerprint,
                    'action': log.action,
                    'result': log.result,
                    'message': log.message,
                    'ip_address': log.ip_address,
                    'created_at': log.created_at.isoformat()
                }
                
                if log.device_info:
                    try:
                        log_dict['device_info'] = json.loads(log.device_info)
                    except:
                        log_dict['device_info'] = log.device_info
                
                result.append(log_dict)
            
            return result
    
    @staticmethod
    def get_admin_logs(limit: int = 50) -> List[Dict]:
        with get_db_session() as session:
            logs = session.query(AdminLog).order_by(
                desc(AdminLog.created_at)
            ).limit(limit).all()
            
            result = []
            for log in logs:
                log_dict = {
                    'id': log.id,
                    'action': log.action,
                    'device_fingerprint': log.device_fingerprint,
                    'ip_address': log.ip_address,
                    'created_at': log.created_at.isoformat()
                }
                
                if log.details:
                    try:
                        log_dict['details'] = json.loads(log.details)
                    except:
                        log_dict['details'] = log.details
                
                result.append(log_dict)
            
            return result


class HealthService:
    
    @staticmethod
    def check_mysql() -> Tuple[str, Optional[str]]:
        try:
            with get_db_session() as session:
                session.execute(text('SELECT 1'))
            return 'connected', None
        except Exception as e:
            return 'disconnected', str(e)
