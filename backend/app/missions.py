"""Motion Quest level content — no plain jumping.

Keep all four checkpoint labels in CLASSES in the exact trained order.
Missions use clapping, jumping jacks and squatting.
"""
CLASSES = ("jumping", "jumping_jacks", "clapping", "squatting")
ACTION_NAMES = {
    "jumping": "Jump",
    "jumping_jacks": "Do a jumping jack",
    "clapping": "Clap your hands",
    "squatting": "Do a squat",
}

MISSIONS = [
    {
        "id": "forest",
        "title": "The Lost Little Seed",
        "emoji": "🌱",
        "story": "Tiki found a mysterious seed in the forest. Help him find a home where it can grow!",
        "steps": [
            {"action": "squatting", "prompt": "Crouch down to discover the tiny seed.", "reward_icon": "🌰", "reward_title": "Mystery seed found!", "reward_story": "Tiki spots a tiny seed hiding under a leaf. You found it!"},
            {"action": "clapping", "prompt": "Clap your hands to call Tiki over.", "reward_icon": "🐯", "reward_title": "Tiki is here!", "reward_story": "Tiki hears your signal and brings the little seed to a sunny clearing."},
            {"action": "jumping_jacks", "prompt": "Do a jumping jack to call the sunshine and help the seed grow.", "reward_icon": "🌱", "reward_title": "Your seed has sprouted!", "reward_story": "In our story, the warm sunshine reaches the seed and a little green sprout appears."},
        ],
        "fact": "Plants use sunlight, water and carbon dioxide to make their own food. This is called photosynthesis!",
    },
    {
        "id": "ocean",
        "title": "The Rainbow Reef",
        "emoji": "🐢",
        "story": "A little turtle needs your help finding the colorful coral reef. Let's explore the ocean!",
        "steps": [
            {"action": "squatting", "prompt": "Squat to look beneath the waves.", "reward_icon": "🐚", "reward_title": "A shiny seashell!", "reward_story": "Your turtle guide discovers a shell on the sandy ocean floor."},
            {"action": "jumping_jacks", "prompt": "Do a jumping jack to send a big starfish signal.", "reward_icon": "⭐", "reward_title": "The starfish sees you!", "reward_story": "A friendly starfish points the way to the hidden reef."},
            {"action": "clapping", "prompt": "Clap to greet the friendly fish at the colorful reef.", "reward_icon": "🐠", "reward_title": "The reef is alive!", "reward_story": "Colorful fish swim around you. You found the turtle’s rainbow reef!"},
        ],
        "fact": "Corals are animals, not plants or rocks. Many tiny coral animals live together and build reefs!",
    },
    {
        "id": "garden",
        "title": "The Secret Flower Garden",
        "emoji": "🐝",
        "story": "Buzzy the bee is looking for bright flowers. Help Buzzy discover the garden's secret!",
        "steps": [
            {"action": "clapping", "prompt": "Clap to say hello to Buzzy the bee.", "reward_icon": "🐝", "reward_title": "Buzzy is your friend!", "reward_story": "Buzzy buzzes toward you, ready to search for flowers."},
            {"action": "squatting", "prompt": "Squat to discover a flower close to the ground.", "reward_icon": "🌷", "reward_title": "A flower discovered!", "reward_story": "Buzzy finds a bright flower filled with pollen."},
            {"action": "jumping_jacks", "prompt": "Do a jumping jack to pretend to spread your wings with Buzzy.", "reward_icon": "🌸", "reward_title": "The garden is blooming!", "reward_story": "Buzzy flies from flower to flower, carrying pollen along the way."},
        ],
        "fact": "Bees carry pollen between flowers. This helps many plants make seeds and fruit!",
    },
    {
        "id": "moon",
        "title": "The Moonlight Mystery",
        "emoji": "🚀",
        "story": "Wondi has landed on the Moon and spotted a strange shape. Help investigate the mystery!",
        "steps": [
            {"action": "jumping_jacks", "prompt": "Do a jumping jack like a star to signal your rocket’s arrival.", "reward_icon": "🚀", "reward_title": "Rocket has landed!", "reward_story": "Wondi opens the rocket door and discovers the silent lunar landscape."},
            {"action": "squatting", "prompt": "Squat to look closely at a moon rock.", "reward_icon": "🪨", "reward_title": "Moon rock collected!", "reward_story": "A shiny moon rock gives Wondi a clue about the Moon’s surface."},
            {"action": "clapping", "prompt": "Clap to signal Wondi to look at the bright Moon.", "reward_icon": "🌙", "reward_title": "Moon mystery solved!", "reward_story": "Wondi sees sunlight shining on the Moon and discovers where its glow comes from."},
        ],
        "fact": "The Moon does not make its own light. We see it because sunlight reflects off its surface!",
    },
]

BY_ID = {mission["id"]: mission for mission in MISSIONS}
