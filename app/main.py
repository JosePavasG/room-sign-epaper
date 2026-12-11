"""Runs after boot.py on every wake. The program is lib/sign.py, kept there so that it can be precompiled."""

import machine

try:
    import sign

    sign.main()
except Exception as error:  # whatever goes wrong, never stay awake with dead keys: sleep and try again
    print("cycle failed:", repr(error))
    try:
        sign.sleep_for(60)
    except Exception:
        machine.deepsleep(60000)
