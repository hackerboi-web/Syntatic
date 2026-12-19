"""Build static/img/icons.svg from Lucide (ISC licence). Usage: python tools/build_icons.py <lucide-icons-dir>
Edit ICONS to add one: the key is the name used in templates, the value is the Lucide file name."""
import re, sys
from pathlib import Path

ICONS = {
 "bot": "bot", "message": "message-square", "layers": "layers", "volume": "volume-2", "mic": "mic", "upload": "upload",
 "sliders": "sliders-horizontal", "tag": "tag", "layout": "layout-dashboard", "bar": "chart-column", "book": "book-open",
 "square": "square", "camera": "camera", "image": "image", "shield": "shield-check", "gamepad": "gamepad-2", "cart": "shopping-cart",
 "blocks": "blocks", "code": "code-xml", "life-buoy": "life-buoy", "activity": "activity", "help": "circle-help", "info": "info",
 "cpu": "cpu", "zap": "zap", "sparkles": "sparkles", "eye": "eye", "menu": "menu", "x": "x", "chevron-down": "chevron-down",
 "chevron-right": "chevron-right", "chevron-left": "chevron-left", "arrow-right": "arrow-right", "arrow-up": "arrow-up", "arrow-down": "arrow-down",
 "home": "house", "gem": "gem", "key": "key-round", "search": "search", "copy": "copy", "check": "check", "refresh": "refresh-cw",
 "trash": "trash-2", "plus": "plus", "download": "download", "play": "play", "pause": "pause", "send": "send-horizontal",
 "stop": "square", "alert": "triangle-alert", "user": "user-round", "log-out": "log-out", "external": "external-link",
 "discord": "message-circle", "video": "video", "cloud-up": "cloud-upload", "percent": "percent", "gauge": "gauge", "ticket": "ticket",
 "coins": "coins", "music": "music", "user-plus": "user-plus", "image-off": "image-off", "star": "star", "command": "command",
 "panel": "panel-left", "check-circle": "circle-check", "x-circle": "circle-x", "file": "file-text", "wifi-off": "wifi-off",
 "rotate": "rotate-ccw", "thumb": "thumbs-up", "mail": "mail", "lock": "lock", "clock": "clock", "pencil": "pencil", "history": "history",
 "heart": "heart", "gift": "gift", "printer": "printer", "cake": "cake-slice", "usb": "usb", "users": "users", "wine": "wine",
 "hammer": "hammer", "palette": "palette", "party": "party-popper", "guestbook": "book-heart", "candy": "candy", "flame": "flame",
 "scissors": "scissors", "mail-open": "mail-open", "pen": "pen-tool", "calendar": "calendar", "pin": "map-pin", "hand-heart": "hand-heart", "sticker": "sticker", "smartphone": "smartphone", "minus": "minus",
}
src = Path(sys.argv[1]); out = ['<svg xmlns="http://www.w3.org/2000/svg" style="display:none">']
for name, file in ICONS.items():
    svg = (src / f"{file}.svg").read_text()
    inner = re.search(r"<svg[^>]*>(.*)</svg>", svg, re.S).group(1)
    inner = re.sub(r"\s+", " ", inner).strip()
    out.append(f'<symbol id="{name}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{inner}</symbol>')
out.append("</svg>")
Path(__file__).resolve().parent.parent.joinpath("app/static/img/icons.svg").write_text("\n".join(out))
print(len(ICONS), "icons")
