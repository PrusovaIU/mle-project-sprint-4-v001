from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from .artifacts import ArtifactsSettings
from .s3 import S3Settings


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_nested_delimiter="__",
        extra="ignore",
    )

    s3: S3Settings
    artifacts: ArtifactsSettings = Field(
        default_factory=ArtifactsSettings
    )
