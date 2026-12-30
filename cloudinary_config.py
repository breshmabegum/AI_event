import os
import cloudinary


def configure_cloudinary():
    """Configure Cloudinary from environment variables or defaults."""
    cloud_name = os.getenv("CLOUDINARY_CLOUD_NAME", "dr9a7in2")
    api_key = os.getenv("CLOUDINARY_API_KEY", "248759673993831")
    api_secret = os.getenv("CLOUDINARY_API_SECRET", "JoxkdcbtmUUkXeUsmasR7yKXwNI")

    cloudinary.config(
        cloud_name=cloud_name,
        api_key=api_key,
        api_secret=api_secret,
        secure=True,
    )


configure_cloudinary()
