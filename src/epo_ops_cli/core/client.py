# -*- coding: utf-8 -*-
"""Transport layer for OPS 3.2: OAuth2 auth, request primitive,
quota-header parsing and local usage accounting."""
import os
import time
import base64
import json

import requests

HOME_DIR = os.path.join(os.path.expanduser("~"), ".epo")
CFG = os.path.join(HOME_DIR, "ops_config.json")
LOG = os.path.join(HOME_DIR, "ops_usage.log")
AUTH = "https://ops.epo.org/3.2/auth/accesstoken"
REST = "https://ops.epo.org/3.2/rest-services"


class UnverifiedParameterError(ValueError):
    """Query field/construct not verifiable against the official catalogue."""


class OpsClient:
    def __init__(self, cfg_path=None):
        cfg = json.load(open(cfg_path or CFG, encoding="utf-8"))
        self.key, self.secret = cfg["consumer_key"].strip(), cfg["consumer_secret"].strip()
        self._tok, self._tok_exp = None, 0
        self.quota_state = {}          # parsed X-Throttling-Control response header
        self.last_status = None
        os.makedirs(HOME_DIR, exist_ok=True)

    def _token(self):
        """Return a cached access token; fetch a new one when missing or expiring."""
        if self._tok and time.time() < self._tok_exp - 60:
            return self._tok
        r = requests.post(AUTH, data={"grant_type": "client_credentials"},
                          headers={"Authorization": "Basic " + base64.b64encode(
                              ("%s:%s" % (self.key, self.secret)).encode()).decode()}, timeout=60)
        r.raise_for_status()
        d = r.json()
        self._tok, self._tok_exp = d["access_token"], time.time() + int(d.get("expires_in", 1200))
        return self._tok

    def request(self, path, data=None, headers=None, timeout=90):
        """GET (path) or POST (bulk body). Returns requests.Response.

        Never retries automatically: a timed-out request may already have
        consumed quota — the retry decision belongs to the caller.
        """
        h = {"Accept": "application/xml", "Authorization": "Bearer " + self._token()}
        if data is not None:
            h["Content-Type"] = "text/plain"
        h.update(headers or {})
        r = (requests.post(REST + path, data=data.encode(), headers=h, timeout=timeout)
             if data is not None else requests.get(REST + path, headers=h, timeout=timeout))
        self.last_status = r.status_code
        thr = r.headers.get("X-Throttling-Control", "")
        if thr:
            self.quota_state = dict(p.split("=") for p in thr.replace(")", "").split(",") if "=" in p)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write("%s\t%s\t%s\t%d\t\n" % (time.strftime("%Y-%m-%d %H:%M:%S"),
                    (data or path)[:100].replace("\n", "+"), r.status_code, len(r.content)))
        return r

    def usage(self):
        """Official EPO usage endpoint: today's quota consumption."""
        r = requests.get("https://ops.epo.org/3.2/developers/me/stats/usage?timeRange=" +
                         time.strftime("%d/%m/%Y"),
                         headers={"Authorization": "Bearer " + self._token()}, timeout=60)
        return r.json() if r.status_code == 200 else {"error": r.status_code}
