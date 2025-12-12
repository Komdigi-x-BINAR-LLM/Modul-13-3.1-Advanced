import json
import logging
from datetime import datetime, UTC

# formatter untuk setiap log
class JSONFormatter(logging.Formatter):
    def format(self, record):
        # 4 data di bawah ini by default selalu ada
        payload = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "logger": record.name,
        }
        # setiap baris log adalah json individual
        return json.dumps(payload)
# inisiasi logger
logger = logging.getLogger("demo")
logger.setLevel(logging.DEBUG)

# mengatur agar handler yang 
# mengatur bagaimana log mengirimkan output
# agar menggunakan formatter di atas
handler = logging.StreamHandler()
handler.setFormatter(JSONFormatter())

logger.addHandler(handler)

logger.info("ini log info")
logger.debug("ini log debug")
logger.warning("ini log warning")
logger.error("ini log error")
