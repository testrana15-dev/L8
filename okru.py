"""
ok.ru REST API wrapper — video upload + info polling
Docs: https://apiok.ru/en/dev/methods/rest/video/
"""

import hashlib
import time
import os
import requests


class OkRuUploader:
    BASE_URL = "https://api.ok.ru/fb.do"

    def __init__(self, access_token: str, app_key: str, secret_key: str):
        self.access_token = access_token
        self.app_key      = app_key
        self.secret_key   = secret_key

    # ── Signature calculation ──────────────────────────────────────────────────
    def _session_secret(self) -> str:
        raw = f"{self.access_token}{self.secret_key}"
        return hashlib.md5(raw.encode()).hexdigest()

    def _sign(self, params: dict) -> str:
        """
        Compute ok.ru API request signature.
        Exclude 'access_token' and 'sig' from sorted concat, then:
            sig = MD5( sorted_params + session_secret )
        """
        session_secret = self._session_secret()
        sorted_str = "".join(
            f"{k}={v}"
            for k, v in sorted(params.items())
            if k not in ("access_token", "sig")
        )
        raw = f"{sorted_str}{session_secret}"
        return hashlib.md5(raw.encode()).hexdigest()

    # ── Generic API call ───────────────────────────────────────────────────────
    def _call(self, method: str, extra: dict | None = None) -> dict:
        params = {
            "application_key": self.app_key,
            "format":          "json",
            "method":          method,
            "access_token":    self.access_token,
        }
        if extra:
            params.update(extra)

        params["sig"] = self._sign(params)
        resp = requests.get(self.BASE_URL, params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()

        if "error_code" in data:
            raise RuntimeError(
                f"ok.ru API error {data['error_code']}: {data.get('error_msg', '')}"
            )
        return data

    # ── Step 1: Get upload URL + video_id ─────────────────────────────────────
    def _get_upload_url(self, title: str) -> tuple[str, str]:
        """Returns (upload_url, video_id)."""
        data = self._call("video.upload", {"title": title})
        upload_url = data.get("upload_url")
        video_id   = str(data.get("video_id", ""))
        if not upload_url:
            raise RuntimeError(f"video.upload returned no upload_url: {data}")
        return upload_url, video_id

    # ── Step 2: POST the file to upload URL ────────────────────────────────────
    def _post_file(self, upload_url: str, local_path: str) -> dict:
        fname = os.path.basename(local_path)
        with open(local_path, "rb") as fh:
            resp = requests.post(
                upload_url,
                files={"video_file": (fname, fh, "video/x-matroska")},
                timeout=7200,          # 2 h — large files
            )
        resp.raise_for_status()
        return resp.json()

    # ── Step 3: Poll until video is ready ─────────────────────────────────────
    def _wait_for_ready(
        self,
        video_id: str,
        poll_interval: int = 15,
        max_wait: int = 1800,
    ) -> dict:
        """
        Poll video.getInfo every `poll_interval` seconds until status == READY
        or max_wait seconds have elapsed.
        Returns the info dict (contains 'url' key with CDN link).
        """
        deadline = time.time() + max_wait
        while time.time() < deadline:
            try:
                info = self._call(
                    "video.getInfo",
                    {"video_id": video_id, "fields": "id,status,url,player"},
                )
                status = info.get("status", "")
                if status == "READY":
                    return info
                if status in ("BLOCKED", "DELETED", "ERROR"):
                    raise RuntimeError(f"Video processing failed — status: {status}")
            except RuntimeError as e:
                # getInfo may 404 right after upload; keep polling
                if "error_code" in str(e):
                    pass
                else:
                    raise
            time.sleep(poll_interval)

        raise TimeoutError(
            "Video did not become READY within 30 minutes. "
            "Check ok.ru manually: https://ok.ru/video/my"
        )

    # ── Public method ──────────────────────────────────────────────────────────
    def upload(self, local_path: str, title: str) -> tuple[str, str]:
        """
        Full upload pipeline.

        Returns:
            (video_id, cdn_url)

        cdn_url is the ok.ru watch page; for direct embed use:
            https://ok.ru/videoembed/{video_id}
        """
        print(f"[okru] Getting upload URL for '{title}'…")
        upload_url, video_id = self._get_upload_url(title)

        print(f"[okru] Uploading file to {upload_url[:60]}…")
        resp = self._post_file(upload_url, local_path)
        print(f"[okru] Upload response: {resp}")

        # ok.ru may embed the real video_id in the POST response
        if "video_id" in resp:
            video_id = str(resp["video_id"])

        print(f"[okru] Waiting for video {video_id} to be processed…")
        info = self._wait_for_ready(video_id)

        # Prefer the direct URL from info; fall back to watch page
        cdn_url = info.get("url") or info.get("player") or f"https://ok.ru/video/{video_id}"
        print(f"[okru] Done! CDN URL: {cdn_url}")
        return video_id, cdn_url

