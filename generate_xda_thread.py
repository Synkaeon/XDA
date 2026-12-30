#!/usr/bin/env python3
"""Writes the XDA thread of a device. Usage: ./generate_xda_thread.py <codename>"""
import json, os, re, sys, urllib.error, urllib.request
from datetime import date, datetime, timezone

OTA = "https://raw.githubusercontent.com/Synkaeon/OTA/cnb"


def fetch(kind, codename):
    try:
        with urllib.request.urlopen(f"{OTA}/{kind}/{codename}.json", timeout=30) as r:
            return (json.load(r).get("response") or [{}])[0]
    except urllib.error.HTTPError:
        return {}


def ask(text, default="", pattern=""):
    while True:
        answer = input(f"{text}{f' [{default}]' if default else ''}: ").strip() or default
        if re.fullmatch(pattern or ".*", answer):
            return answer
        print("That does not look right, try again.")


def ask_list(text):
    print(f"{text} (one per line, empty line when done)")
    return list(iter(lambda: input("> ").strip(), ""))


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    codename = sys.argv[1]
    device, build = fetch("devices", codename), fetch("builds", codename)
    if not device or not build.get("download"):
        sys.exit(f"Add {codename} and its download link to the OTA repo first")

    url = r"https://\S+"
    android = ask("Android version", "17 QPR2")
    codenames = ask("Codenames, separated by /", codename)
    today = date.today()
    patch = ask("Security patch (YYYY-MM)", f"{today:%Y-%m}", r"\d{4}-(0[1-9]|1[0-2])")
    profile = ask("Your XDA profile link", pattern=r"https://xdaforums\.com/m/\S+")
    kernel = ask("Kernel source link", pattern=url)
    features = ask("Features only this device has (empty to skip)")
    firmware = ask("Firmware note, e.g. the zip includes firmware X (empty to skip)")
    issues = ask_list("Known issues")
    images = []
    for line in ask_list("Images to flash first, as: partition link"):
        part, _, link = line.partition(" ")
        if not re.fullmatch(url, link.strip()):
            sys.exit(f"Not a partition and a link: {line}")
        images.append((part, link.strip()))
    guide = ask("Link to your own flashing guide (empty for the standard steps)", pattern=f"({url})?")

    # The website always has the newest build, so the thread does not need a new link each time.
    rom = f"https://synkaeon.github.io/downloads/#{codename}"
    steps = [f"Download the latest ROM from the [URL='{rom}']website[/URL]"]
    if images:
        links = [f"[URL='{link}']{part}[/URL]" for part, link in images]
        steps.append("Download the images: " + ", ".join(links))
    if guide:
        steps += [f"Follow [URL='{guide}']this guide[/URL]", "Format data if you come from any other ROM"]
    else:
        if images:
            steps.append("Reboot to bootloader")
            steps += [f"fastboot flash {part} {part}.img" for part, _ in images]
            steps.append("fastboot reboot recovery")
        else:
            steps.append("Reboot to recovery")
        steps += ["Go to Factory reset -> Format data/factory reset and confirm",
                  "Go back, then to Apply update -> Apply from ADB",
                  'adb sideload rom.zip (replace "rom" with the actual filename)']

    author, year = device["maintainer"], patch[:4]
    donate = device.get("paypal")
    built = datetime.fromtimestamp(build["timestamp"], timezone.utc)
    image = "https://raw.githubusercontent.com/Synkaeon/.github/main/profile/xda/donate.png"
    values = {
        "device": device["device"], "codename": codename, "codenames": codenames,
        "version": build["version"], "android": android, "kernel": kernel,
        "device_features": f"[*][B]For {codename}:[/B] {features}\n" if features else "",
        "issues": "[LIST]\n" + "".join(f"[*]{i}\n" for i in issues or ["Nothing known so far"]) + "[/LIST]\n",
        "firmware": f"[COLOR=rgb(251, 160, 38)](Note: {firmware})[/COLOR]\n" if firmware else "",
        "steps": "".join(f"[*]{s}\n" for s in steps),
        "donate": f"[URL='{donate}'][IMG]{image}[/IMG][/URL] " if donate else "",
        "patch_url": f"https://source.android.com/docs/security/bulletin/{year}/{patch}-01",
        "patch_name": f"{date.fromisoformat(patch + '-01'):%B %Y}",
        "author": f"[URL='{profile}']{author}[/URL]",
    }
    with open(os.path.join(sys.path[0], "template.txt")) as f:
        thread = re.sub(r"\{(\w+)\}", lambda m: values[m[1]], f.read())
    with open(f"{codename}.txt", "w") as f:
        f.write(thread)
    status = "OFFICIAL" if "Official" in build["filename"] else "UNOFFICIAL"
    print(f"\nTitle: [ROM][{android}][{codename}] {status} Synkaeon {build['version']} [{built:%m/%d/%y}]")
    print(f"Thread saved to {codename}.txt, paste it with the BBCode toggle on.")


main()
