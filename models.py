from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean, Index
from sqlalchemy.sql import func
from database import Base

class Device(Base):
    __tablename__ = 'devices'
    
    device_fingerprint = Column(String(64), primary_key=True, comment='设备指纹(SHA256)')
    
    device_note = Column(String(255), default='', comment='设备备注')
    brand = Column(String(50), default='', comment='设备品牌')
    model = Column(String(100), default='', comment='设备型号')
    android_version = Column(String(20), default='', comment='Android版本')
    
    is_enabled = Column(Boolean, default=True, comment='是否启用')
    expire_time = Column(DateTime, nullable=True, comment='授权过期时间，NULL为永久')
    
    token = Column(String(64), nullable=True, comment='当前Token(SHA256)')
    last_used_at = Column(DateTime, nullable=True, comment='最后使用时间')
    
    created_at = Column(DateTime, server_default=func.now(), comment='创建时间')
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), comment='更新时间')
    
    __table_args__ = (
        Index('idx_enabled', 'is_enabled'),
        Index('idx_expire', 'expire_time'),
        {'comment': '设备管理表'}
    )

class AuthLog(Base):
    __tablename__ = 'auth_logs'
    
    id = Column(Integer, primary_key=True, autoincrement=True, comment='自增ID')
    device_fingerprint = Column(String(64), nullable=False, comment='设备指纹')
    action = Column(String(50), nullable=False, comment='操作类型')
    result = Column(Boolean, nullable=False, comment='结果')
    message = Column(String(255), default='', comment='消息')
    device_info = Column(Text, nullable=True, comment='设备详细信息(JSON)')
    ip_address = Column(String(45), default='', comment='IP地址')
    created_at = Column(DateTime, server_default=func.now(), comment='创建时间')
    
    __table_args__ = (
        Index('idx_fingerprint', 'device_fingerprint'),
        Index('idx_action', 'action'),
        Index('idx_result', 'result'),
        Index('idx_created', 'created_at'),
        {'comment': '授权验证日志表'}
    )

class AdminLog(Base):
    __tablename__ = 'admin_logs'
    
    id = Column(Integer, primary_key=True, autoincrement=True, comment='自增ID')
    action = Column(String(50), nullable=False, comment='操作类型')
    device_fingerprint = Column(String(64), default='', comment='设备指纹')
    details = Column(Text, nullable=True, comment='操作详情(JSON)')
    ip_address = Column(String(45), default='', comment='IP地址')
    created_at = Column(DateTime, server_default=func.now(), comment='创建时间')
    
    __table_args__ = (
        Index('idx_action', 'action'),
        Index('idx_created', 'created_at'),
        {'comment': '管理员操作日志表'}
    )
