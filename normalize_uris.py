import json
import sys
import ipaddress
import tldextract

# Use bundled PSL (works offline and consistently)
extractor = tldextract.TLDExtract(suffix_list_urls=None)


def normalize_uri(uri: str):
    if not isinstance(uri, str):
        return uri

    uri = uri.strip()

    if not uri:
        return uri

    ext = extractor(uri)

    # Standard domain
    if ext.domain and ext.suffix:
        return f"{ext.domain}.{ext.suffix}"

    # localhost / custom schemes / bare names
    if ext.domain:
        return ext.domain

    # IP addresses
    try:
        ipaddress.ip_address(uri)
        return uri
    except Exception:
        pass

    return uri


def extract_match(uri: str):
    ext = extractor(uri)

    if ext.domain:
        return ext.domain

    return uri


def process(data):

    normalized = 0
    duplicates = 0
    inserted = 0

    for item in data.get("items", []):

        login = item.get("login")
        if not isinstance(login, dict):
            continue

        uris = login.get("uris")
        if not isinstance(uris, list):
            continue

        # Normalize every URI
        for obj in uris:
            if not isinstance(obj, dict):
                continue

            if "uri" not in obj:
                continue

            before = obj["uri"]
            after = normalize_uri(before)

            if before != after:
                normalized += 1

            obj["uri"] = after

        # Remove duplicates
        seen = set()
        new_uris = []

        for obj in uris:

            if not isinstance(obj, dict):
                new_uris.append(obj)
                continue

            uri = obj.get("uri")

            if not isinstance(uri, str):
                new_uris.append(obj)
                continue

            if uri in seen:
                duplicates += 1
                continue

            seen.add(uri)
            new_uris.append(obj)

        uris[:] = new_uris

        # Find first uri
        first = None
        for obj in uris:
            if isinstance(obj, dict) and obj.get("uri"):
                first = obj["uri"]
                break

        if not first:
            continue

        match = {
            "uri": extract_match(first),
            "match": 5
        }

        if not (
            len(uris) > 0
            and uris[0].get("uri") == match["uri"]
            and uris[0].get("match") == 5
        ):
            uris.insert(0, match)
            inserted += 1

    print(f"Normalized : {normalized}")
    print(f"Duplicates : {duplicates}")
    print(f"Inserted   : {inserted}")


def main():

    if len(sys.argv) != 3:
        print("Usage:")
        print("python normalize_uris.py input.json output.json")
        return

    with open(sys.argv[1], encoding="utf-8") as f:
        data = json.load(f)

    process(data)

    with open(sys.argv[2], "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
