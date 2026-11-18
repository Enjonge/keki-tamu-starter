import os


def main() -> None:
    import uvicorn

    uvicorn.run(
        "keki_tamu.app:app",
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "8000")),
        proxy_headers=True,
        forwarded_allow_ips="*",
    )
