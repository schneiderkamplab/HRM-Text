"""Repeat the 20 Danish requests with the two Gemma roles reversed."""

import asyncio

from scripts.dfm16_v12.da_requests import JUDGE, WRITER, main

NAME = "da-requests-31b-01"

if __name__ == "__main__":
    asyncio.run(main(NAME, JUDGE, WRITER))
