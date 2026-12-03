import asyncio
import tkinter as tk

import customtkinter as ctk

from app.gui import TTSApp


async def run_tk_async(app: TTSApp, loop: asyncio.AbstractEventLoop, interval: float = 0.03):
    """Pump the Tk event loop inside asyncio.

    If the window disappears (TclError) the loop is stopped so the program can exit.
    Cancellation (normal shutdown) must NOT stop the loop, so there is no `finally` here.
    """
    try:
        while True:
            app.update()
            await asyncio.sleep(interval)
    except (tk.TclError, ctk.CTkError):
        loop.stop()


def main():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    app = TTSApp(loop=loop)
    loop.create_task(run_tk_async(app, loop))

    try:
        loop.run_forever()
    finally:
        pending = [t for t in asyncio.all_tasks(loop) if not t.done()]
        for task in pending:
            task.cancel()
        if pending:
            loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
        loop.close()


if __name__ == "__main__":
    main()
