# PocketPay-Server/app/utils/ip_info.py

import ipaddress
import requests


class IPInfo:
    def __init__(self, ip_address: str):
        self.ip_address = ip_address
        self.data = None

    def validate(self) -> bool:
        try:
            ipaddress.ip_address(self.ip_address)
            return True
        except ValueError:
            return False

    def fetch(self) -> dict:
        if not self.validate():
            raise ValueError(f"Invalid IP address: {self.ip_address}")

        url = f"https://ipinfo.io/{self.ip_address}/json"

        try:
            response = requests.get(url, timeout=5)
            response.raise_for_status()

            self.data = response.json()
            return self.data

        except requests.RequestException as e:
            raise RuntimeError(
                f"Failed to fetch IP information: {e}"
            )

    def get(self, key: str, default=None):
        if self.data is None:
            self.fetch()

        return self.data.get(key, default)

    def to_dict(self) -> dict:
        if self.data is None:
            self.fetch()

        return {
            "ip": self.data.get("ip"),
            "hostname": self.data.get("hostname"),
            "city": self.data.get("city"),
            "region": self.data.get("region"),
            "country": self.data.get("country"),
            "location": self.data.get("loc"),
            "organization": self.data.get("org"),
            "postal": self.data.get("postal"),
            "timezone": self.data.get("timezone"),
        }


# if __name__ == "__main__":
#     ipinfo = IPInfo()