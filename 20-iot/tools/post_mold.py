"""Send one mold-check result to the local server.

Example: python3 tools/post_mold.py SUSPECT --detector demo-anomaly --score 0.7 --threshold 0.55 --simulated
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("verdict", choices=["NORMAL", "SUSPECT", "CANNOT_JUDGE"])
    parser.add_argument("--detector", required=True)
    parser.add_argument("--score", type=float)
    parser.add_argument("--threshold", type=float)
    parser.add_argument("--camera")
    parser.add_argument("--bay", type=int, help="which bay was checked")
    parser.add_argument("--note")
    parser.add_argument("--simulated", action="store_true", help="mark as not from a real crop photo")
    parser.add_argument("--url", default="http://127.0.0.1:8770")
    parser.add_argument("--secrets", default=str(Path(__file__).resolve().parent.parent / "data" / "secrets.json"))
    args = vars(parser.parse_args(argv))
    url, path = args.pop("url"), args.pop("secrets")
    token = os.environ.get("FYP_API_TOKEN") or json.loads(Path(path).read_text())["user_token"]
    request = urllib.request.Request(url.rstrip("/") + "/api/v1/mold", data=json.dumps(args).encode(),
                                     headers={"Content-Type": "application/json",
                                              "Authorization": f"Bearer {token}"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(request, timeout=5) as response:
            print(response.read().decode())
    except urllib.error.HTTPError as error:
        print(error.read().decode(), file=sys.stderr)
        return 1
    except (urllib.error.URLError, OSError) as error:
        print(f"server not reachable: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
