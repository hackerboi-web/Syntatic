"""Site copy and structure. Edit here to change navigation, plans, FAQ and snippets."""

SITE = {
    "name": "Syntatic",
    "tagline": "AI tools, Discord bots and dashboards, all in one place.",
    "description": "Syntatic is home to Orbitix AI, custom Discord bots, handmade Shems Cards and Invitations, photo booth hire, Naylorized Creations and Roblox resources.",
    "author": "Jolly Tax Collector",
    "year": 2026,
}

# Sidebar and command palette. (label, url, icon)
NAV = [
    {"label": "Orbitix AI", "icon": "bot", "links": [
        ("Chat", "/orbitix/chat", "message"), ("Models", "/orbitix/models", "layers"),
        ("Text to Speech", "/orbitix/tts", "volume"), ("Speech to Text", "/orbitix/stt", "mic"),
        ("Upload & Analyze", "/orbitix/upload", "upload"), ("Advanced", "/orbitix/advanced", "sliders"),
        ("Pricing", "/orbitix/pricing", "tag")]},
    {"label": "Shems Cards and Invitations", "icon": "mail-open", "links": [("Cards and invitations", "/shems/cards", "mail-open")]},
    {"label": "Photo Booth Hire", "icon": "camera", "links": [("Booths and add-ons", "/booth", "camera")]},
    {"label": "Naylorized Creations", "icon": "gift", "links": [("Personalised gifts", "/naylorized", "gift")]},
    {"label": "Discord Services", "icon": "gamepad", "links": [
        ("Overview", "/discord", "gamepad"), ("Order a bot", "/discord/order", "cart")]},
    {"label": "Roblox", "icon": "blocks", "links": [("Resources", "/roblox", "code")]},
    {"label": "Support", "icon": "life-buoy", "links": [
        ("Contact", "/support", "message"), ("Status", "/status", "activity"), ("FAQ", "/faq", "help")]},
    {"label": "About", "icon": "info", "links": [("About", "/about", "info"), ("Tech stack", "/about/tech", "cpu")]},
]

# Reachable by direct URL only: hidden from navigation, search, home, sitemap and search engines.
PRIVATE_PATHS = frozenset({"/shems/bar"})

# path -> (template, title, meta description). Drives routes, sitemap and <title>.
PAGES = {
    "/orbitix/chat": ("chat", "Orbitix Chat", "Chat with Orbitix AI models. Conversations stay in your browser."),
    "/orbitix/advanced": ("advanced", "Orbitix Advanced", "Tune temperature and instructions, and see what each Orbitix model is told."),
    "/orbitix/tts": ("tts", "Text to Speech", "Turn text into expressive speech with Orbitix Voice."),
    "/orbitix/stt": ("stt", "Speech to Text", "Transcribe recordings and files with Orbitix Listen."),
    "/orbitix/upload": ("upload", "Upload & Analyze", "Ask Orbitix about images, documents and code files."),
    "/orbitix/pricing": ("pricing", "Pricing", "Orbitix plans: Free, Syntatic Plus and Pro."),
    "/orbitix/models": ("models", "Orbitix Models", "Compare every Orbitix model and read its guide."),
    "/shems/bar": ("bar", "Shems Bar", "Order drinks and snacks from the Shems home bar."),
    "/shems/cards": ("cards", "Shems Cards and Invitations", "Handmade cards and invitations, made to order for birthdays, weddings, babies and every occasion."),
    "/booth": ("booth", "Photo Booth Hire", "Photo booth hire for parties and events: selfie pod, seated booth or standing booth, with every photo printed."),
    "/naylorized": ("creations", "Naylorized Creations", "Personalised coasters, slate, glasses and more, engraved or sublimated to order."),
    "/discord": ("discord", "Discord Services", "Custom Discord bots built to order."),
    "/discord/order": ("order", "Order a Discord bot", "Tell us what your bot should do."),
    "/roblox": ("roblox", "Roblox Resources", "Copy-ready Luau snippets."),
    "/plus": ("plus", "Syntatic Plus", "Keep ads on and unlock Prime, higher limits and 5% off."),
    "/faq": ("faq", "FAQ", "Answers to common questions about Syntatic."),
    "/about": ("about", "About", "What Syntatic is and who builds it."),
    "/about/tech": ("tech", "Tech Stack", "What Syntatic is built with."),
    "/status": ("status", "Status", "Live service status."),
    "/support": ("support", "Support", "Contact Syntatic support."),
}

PLANS = [  # Placeholder prices. No payment provider is connected.
    {"id": "free", "name": "Free", "price": "£0", "per": "forever", "cta": "Create account", "href": "/login?mode=register",
     "features": ["Spark, Core, Vision, Voice and Listen", "30 chat messages per hour", "Upload & Analyze up to 4 MB", "Community support on Discord"]},
    {"id": "plus", "name": "Syntatic Plus", "price": "£0", "per": "keep ads on", "cta": "How it works", "href": "/plus", "featured": True,
     "features": ["Everything in Free", "100 chat messages per hour", "Permanent 5% discount on purchases", "Early access to new models"]},
    {"id": "pro", "name": "Orbitix Pro", "price": "£4.99", "per": "per month", "cta": "Ask on Discord", "href": "/support",
     "features": ["Everything in Plus", "No ads", "300 chat messages per hour", "Priority support"]},
]
LIMITS = {"guest": 15, "free": 30, "plus": 100, "pro": 300}  # chat messages per hour
HOURLY = {"tts": 20, "stt": 30}

FAQ = [
    ("General", [
        ("What is Syntatic?", "Syntatic is one place for AI tools (Orbitix), custom Discord bots, handmade cards and invitations (Shems), photo booth hire, personalised gifts (Naylorized Creations) and Roblox resources."),
        ("Do I need an account?", "No. Most tools work as a guest. A free account unlocks Orbitix Prime and higher limits."),
    ]),
    ("Orbitix AI", [
        ("What are the Orbitix models?", "Each Orbitix model has its own job and instructions: Spark is fast, Core is balanced, Prime reasons deeply, Vision reads images, Voice speaks and Listen transcribes. The Models page has a guide for each."),
        ("Which model should I pick?", "Start with Core. Use Spark for quick answers, Prime for hard problems and Vision for images."),
        ("Are my chats saved?", "Chats are kept in your own browser. The server forwards your messages to the AI provider to get a reply and does not store them."),
        ("Can Orbitix be wrong?", "Yes. Check important facts, especially medical, legal and financial ones."),
    ]),
    ("Plans", [
        ("What does Syntatic Plus give me?", "Keep ads on and you get higher limits, early access to new models and a permanent 5% discount on purchases."),
        ("How do I pay for Orbitix Pro?", "Online checkout is not open yet. Message us on Discord or use the Support page and we will set it up."),
        ("What are the message limits?", "Guests 15, Free 30, Plus 100 and Pro 300 chat messages per hour."),
    ]),
    ("Photo booth hire", [
        ("What is the minimum hire time?", "Two hours. Extra time can be added and is charged on top."),
        ("Are the photos printed?", "Yes. Every photo is printed at the booth for your guests."),
        ("What extras can I add?", "A candyfloss machine, a USB stick with every photo on it, and a guest book. For the guest book, an extra print of every photo is stuck in for the host."),
    ]),
    ("Cards and gifts", [
        ("Are the cards really handmade?", "Yes. Every Shems card and invitation is made by hand to order."),
        ("What can be personalised in Naylorized Creations?", "Coasters, slate, glasses and more, engraved or printed by sublimation with your names, dates, logos or artwork."),
        ("How do I pay?", "Send an enquiry and we will confirm the price and payment method when we reply. There is no online checkout."),
    ]),
]

ROBLOX = [
    {"title": "Safe teleport with retries", "tag": "Luau", "desc": "Teleport a player and retry if the call fails.",
     "code": "local TeleportService = game:GetService(\"TeleportService\")\n\nlocal function safeTeleport(placeId, player)\n\tfor attempt = 1, 3 do\n\t\tlocal ok, err = pcall(function()\n\t\t\tTeleportService:Teleport(placeId, player)\n\t\tend)\n\t\tif ok then return true end\n\t\twarn(\"Teleport failed (\" .. attempt .. \"): \" .. tostring(err))\n\t\ttask.wait(2)\n\tend\n\treturn false\nend"},
    {"title": "Leaderstats setup", "tag": "Luau", "desc": "Create a Coins value that shows on the player list.",
     "code": "game.Players.PlayerAdded:Connect(function(player)\n\tlocal stats = Instance.new(\"Folder\")\n\tstats.Name = \"leaderstats\"\n\tstats.Parent = player\n\n\tlocal coins = Instance.new(\"IntValue\")\n\tcoins.Name = \"Coins\"\n\tcoins.Value = 0\n\tcoins.Parent = stats\nend)"},
    {"title": "Debounced touch part", "tag": "Luau", "desc": "Stop a touch event firing many times at once.",
     "code": "local part = script.Parent\nlocal busy = false\n\npart.Touched:Connect(function(hit)\n\tif busy then return end\n\tlocal humanoid = hit.Parent:FindFirstChildOfClass(\"Humanoid\")\n\tif not humanoid then return end\n\tbusy = true\n\tprint(hit.Parent.Name .. \" touched the part\")\n\ttask.wait(1)\n\tbusy = false\nend)"},
]

BOT_TYPES = ["Moderation", "Music", "Economy and games", "Tickets and support", "Welcome and roles", "Custom dashboard", "Something else"]


# ---------------------------------------------------------------------------
# Real-world businesses. Every "price" is None until Mum and Dad confirm it:
# set it to a string such as "£45" and it shows on the site automatically.
# ---------------------------------------------------------------------------
PAYMENT_NOTE = "We confirm the price and how to pay when we reply to your enquiry."

CARDS = {
    "products": [
        {"icon": "cake", "name": "Birthday cards", "text": "Handmade for any age, with names, ages and details to suit them.", "price": None},
        {"icon": "heart", "name": "Wedding invitations", "text": "Invitations, save the dates and thank-you cards made to match your day.", "price": None},
        {"icon": "party", "name": "Party invitations", "text": "Christenings, baby showers, graduations and every kind of celebration.", "price": None},
        {"icon": "hand-heart", "name": "Thank you and keepsake cards", "text": "A personal way to say thanks, or a card worth keeping.", "price": None},
        {"icon": "sparkles", "name": "Something different", "text": "Tell us your idea, your colours and your theme, and we will make it.", "price": None},
    ],
    "steps": ["Tell us what you need, how many, and when you need it by.",
              "We reply with a design idea, the price and how to pay.",
              "Your cards are made by hand, then ready to collect or send."],
    "occasions": ["Birthday", "Wedding", "Baby or christening", "Anniversary", "Thank you", "Graduation", "Other"],
}

BOOTH = {
    "min_hours": 2,
    "options": [
        {"id": "selfie-pod", "icon": "smartphone", "name": "Selfie pod", "price": None,
         "text": "A compact, modern pod for quick, fun photos. Takes little space and is easy for any guest to use."},
        {"id": "seated", "icon": "users", "name": "Seated booth", "price": None,
         "text": "A traditional booth with seating, made for groups who want to squeeze in together."},
        {"id": "standing", "icon": "camera", "name": "Standing booth", "price": None,
         "text": "An open standing booth for bigger groups, outfits and props, with room to move."},
    ],
    "included": ["Every photo printed at the booth for your guests", "A minimum of 2 hours at your event", "Set up and pack down by us"],
    "addons": [
        {"id": "candyfloss", "icon": "candy", "name": "Candyfloss machine", "price": None, "text": "Fresh candyfloss for your guests, alongside the booth."},
        {"id": "usb", "icon": "usb", "name": "USB stick", "price": None, "text": "Every photo from your event on a USB stick to keep."},
        {"id": "guestbook", "icon": "guestbook", "name": "Guest book", "price": None, "text": "An extra print of every photo is stuck into a guest book for the host."},
    ],
    "extra_hours": {"icon": "clock", "name": "Extra hours", "price": None, "text": "Anything beyond the 2 hour minimum is charged as extra."},
    "steps": ["Send an enquiry with your date, place and the booth you like.",
              "We check the date and reply with the price and how to pay.",
              "We arrive early, set up, and every guest leaves with their prints."],
}

CREATIONS = {
    "items": [
        {"icon": "square", "name": "Coasters", "text": "Sets for the home or as gifts, with names, dates or artwork.", "price": None},
        {"icon": "layers", "name": "Slate", "text": "Slate coasters, boards and signs, engraved to order.", "price": None},
        {"icon": "wine", "name": "Glasses", "text": "Glasses to drink from, personalised for weddings, birthdays and gifts.", "price": None},
        {"icon": "gift", "name": "And more", "text": "Ask us about other items and ideas. If it can be engraved or printed, we can usually do it.", "price": None},
    ],
    "methods": [
        {"icon": "pen", "name": "Engraving", "text": "Cut into the surface with an engraver for a lasting, classic finish. Suits slate, wood and glass."},
        {"icon": "palette", "name": "Sublimation", "text": "Full colour artwork printed into specially coated items. Suits photos, logos and detailed designs."},
    ],
    "steps": ["Tell us the item, what you would like on it, and any artwork.",
              "We confirm what is possible, the price and how to pay.",
              "Your piece is made and personalised for collection or delivery."],
}

# topic -> (label, [(field, label)]) used by /api/enquiry
ENQUIRY_TOPICS = {
    "cards": ("Shems Cards and Invitations", [("occasion", "Occasion"), ("quantity", "How many"), ("needed_by", "Needed by")]),
    "booth": ("Photo booth hire", [("option", "Booth"), ("event_date", "Event date"), ("location", "Venue or town"), ("hours", "Hours"), ("addons", "Add-ons")]),
    "creations": ("Naylorized Creations", [("item", "Item"), ("method", "Method"), ("quantity", "How many"), ("needed_by", "Needed by")]),
}
