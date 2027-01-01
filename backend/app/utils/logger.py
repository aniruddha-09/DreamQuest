import logging
import sys

def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)]
    )
    for name in ["httpx", "httpcore", "hpack"]:
        logging.getLogger(name).setLevel(logging.WARNING)

setup_logging()
logger = logging.getLogger("dreamquest")
