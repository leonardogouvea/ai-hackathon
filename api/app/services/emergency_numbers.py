"""Static lookup table: ISO 3166-1 alpha-2 country code → local emergency number."""

_EMERGENCY_NUMBERS: dict[str, str] = {
    # Americas
    "BR": "192",   # SAMU (medical); 193 = Bombeiros; 190 = Polícia
    "US": "911",
    "CA": "911",
    "MX": "911",
    "AR": "107",   # SAME
    "CL": "131",
    "CO": "123",
    "PE": "117",
    "UY": "105",
    "VE": "171",
    # Europe — Western
    "DE": "112",
    "FR": "15",    # SAMU; 112 also works
    "ES": "112",   # 061 in some regions (Catalunya, Madrid)
    "IT": "118",
    "PT": "112",
    "GB": "999",
    "IE": "999",
    "NL": "112",
    "BE": "112",
    "CH": "144",
    "AT": "144",
    "LU": "112",
    "MC": "15",    # Monaco — French SAMU
    "AD": "116",   # Andorra
    # Europe — Northern
    "SE": "112",
    "NO": "113",
    "DK": "112",
    "FI": "112",
    "IS": "112",
    # Europe — Eastern
    "PL": "112",
    "CZ": "155",
    "SK": "155",
    "HU": "104",
    "RO": "112",
    "BG": "112",
    "HR": "112",
    "SI": "112",
    "RS": "194",
    "BA": "124",   # Bosnia and Herzegovina
    "ME": "124",   # Montenegro
    "MK": "194",   # North Macedonia
    "AL": "127",   # Albania
    "GR": "166",   # EKAB; 112 also works
    "CY": "112",
    "MT": "112",
    # Europe — Baltic
    "EE": "112",
    "LV": "113",
    "LT": "112",
    # Europe — Former Soviet
    "UA": "103",
    "RU": "103",
    "BY": "103",   # Belarus
    "MD": "903",   # Moldova
    # Asia / Pacific
    "AU": "000",
    "NZ": "111",
    "JP": "119",
    "KR": "119",
    "CN": "120",
    "IN": "108",
    "SG": "995",
    "IL": "101",
    # Africa / Middle East
    "ZA": "10177",
    "AE": "998",
    "SA": "911",
    "NG": "199",
}

_FALLBACK = "112"  # Pan-European / international GSM standard


def get_emergency_number(country_code: str) -> str:
    return _EMERGENCY_NUMBERS.get(country_code.upper(), _FALLBACK)
