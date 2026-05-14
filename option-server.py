import asyncio
import os
import uvicorn
import sys


def main():
    # 🔵 1. Use SelectorEventLoopPolicy on Windows (critical fix)
    if sys.platform.startswith("win"):
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    # 🔵 2. Create a Uvicorn Server programmatically
    config = uvicorn.Config(
        "TradingProject.asgi:application",
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "3030")),
        workers=int(os.getenv("WEB_CONCURRENCY", "1")),
        http="h11",
        log_level=os.getenv("LOG_LEVEL", "info"),
        access_log=os.getenv("ACCESS_LOG", "false").lower() == "true",
        use_colors=False,
        proxy_headers=True,
    )

    server = uvicorn.Server(config)

    # 🔵 3. Start server inside a fresh, clean event loop
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    try:
        loop.run_until_complete(server.serve())
    finally:
        # 🔵 4. Graceful shutdown
        loop.run_until_complete(loop.shutdown_asyncgens())
        loop.close()


if __name__ == "__main__":
    main()
