from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    SECRET_KEY: str = Field(
        default="super123",
        description="密钥用于生成Token"
    )
    
    ADMIN_KEY: str = Field(
        default="super123",
        description="管理员API密钥"
    )
    
    MYSQL_HOST: str = Field(
        default="localhost",
        description="MySQL主机地址"
    )
    
    MYSQL_PORT: int = Field(
        default=3306,
        description="MySQL端口"
    )
    
    MYSQL_USER: str = Field(
        default="root",
        description="MySQL用户名"
    )
    
    MYSQL_PASSWORD: str = Field(
        default="root",
        description="MySQL密码"
    )
    
    MYSQL_DATABASE: str = Field(
        default="device_auth",
        description="MySQL数据库名"
    )
    
    TOKEN_EXPIRE_DAYS: int = Field(
        default=30,
        ge=1,
        le=3650,
        description="Token过期天数（1-3650天）"
    )
    
    SERVER_HOST: str = Field(
        default="0.0.0.0",
        description="服务器监听地址"
    )
    
    SERVER_PORT: int = Field(
        default=5000,
        ge=1,
        le=65535,
        description="服务器监听端口"
    )
    
    DEBUG: bool = Field(
        default=False,
        description="调试模式"
    )
    
    LOG_LEVEL: str = Field(
        default="INFO",
        description="日志级别（DEBUG/INFO/WARNING/ERROR）"
    )


settings = Settings()


if __name__ == "__main__":
    print("=" * 60)
    print("当前配置（Configuration）")
    print("=" * 60)
    print(f"SECRET_KEY: {'*' * 20} (已隐藏)")
    print(f"ADMIN_KEY: {'*' * 20} (已隐藏)")
    print(f"MYSQL_HOST: {settings.MYSQL_HOST}")
    print(f"MYSQL_PORT: {settings.MYSQL_PORT}")
    print(f"MYSQL_USER: {settings.MYSQL_USER}")
    print(f"MYSQL_PASSWORD: {'*' * 10 if settings.MYSQL_PASSWORD else '(未设置)'}")
    print(f"MYSQL_DATABASE: {settings.MYSQL_DATABASE}")
    print(f"TOKEN_EXPIRE_DAYS: {settings.TOKEN_EXPIRE_DAYS}")
    print(f"SERVER_HOST: {settings.SERVER_HOST}")
    print(f"SERVER_PORT: {settings.SERVER_PORT}")
    print(f"DEBUG: {settings.DEBUG}")
    print(f"LOG_LEVEL: {settings.LOG_LEVEL}")
    print("=" * 60)
