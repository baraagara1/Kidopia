"""Seek & Learn: the 11 science lessons and their 48 missions (Eya Riahi, Objective 1).

Each mission has its CONDITIONS (e.g. floats = True): they define the mission, they are not answers.
The AI teacher (services/seek_judge.py) turns each condition into one science question and decides.
`hint` is only a fallback when the AI teacher is not available.
"""

def CH(text, conds, hint): return dict(text=text, conds=conds, hint=hint)   # CH = one challenge (mission)

LESSONS = {
    "float": dict(title="🌊 Why do things float or sink?", experiment=True,
        intro="Some things float on water, others sink. Is it only because they are heavy? Let's find out!",
        missions=[
            CH("Show me something that FLOATS 🛟", [("floats", True)], "Look for something with air inside, or made of wood or plastic."),
            CH("Now show me something that SINKS ⚓", [("floats", False)], "Look for something made of metal, glass or stone."),
            CH("Show me something that floats because it is full of AIR 🎈", [("air_inside", True), ("floats", True)], "A ball, an empty bottle..."),
            CH("Show me something NATURAL that floats 🍎🛟", [("natural", True), ("floats", True)], "Fruits! Apples, oranges, lemons are full of tiny air pockets..."),
            CH("Tricky one! Show me something LIGHT that still SINKS 🪶⚓", [("light", True), ("floats", False)], "Think of small metal things in the kitchen..."),
            CH("Super tricky! Show me something HEAVY that still FLOATS 🏋️🛟", [("heavy", True), ("floats", True)], "Big furniture made of wood..."),
        ],
        conclusion="🧠 Being heavy or light is NOT what decides! A tiny spoon sinks, a big wooden table floats. "
                   "What matters is how heavy something is COMPARED TO THE SAME AMOUNT OF WATER: that's DENSITY. "
                   "Things with air inside are less dense than water, so they float."),
    "weight": dict(title="⚖️ Heavy or light?", experiment=False,
        intro="Everything is pulled down towards the Earth: that's GRAVITY. The stronger the pull, the heavier the object!",
        missions=[
            CH("Show me something LIGHT, that you can lift with one finger 🪶", [("light", True)], "Small things: a spoon, a toothbrush, a fruit..."),
            CH("Show me something HEAVY, that you can't lift alone 🏋️", [("heavy", True)], "Big furniture: a chair, a table, a sofa..."),
            CH("Show me something LIGHTER than an apple 🍎", [("lighter_than:apple", True)], "An apple weighs about 180 g. Look for something smaller or thinner."),
            CH("Show me something HEAVIER than a book 📖", [("heavier_than:book", True)], "A book weighs about 400 g. Look for something bigger."),
            CH("Show me something heavier than an apple but lighter than a book 🍎📖", [("heavier_than:apple", True), ("lighter_than:book", True)],
              "Between 180 g and 400 g: a cup, a bowl, an orange..."),
            CH("Show me something HEAVIER than a laptop 💻", [("heavier_than:laptop", True)], "A laptop weighs about 1.8 kg: think of furniture or a plant pot."),
        ],
        conclusion="🧠 Weight tells us how strongly the Earth pulls an object down (gravity). Big objects are often heavier, "
                   "but not always: a big pillow is lighter than a small stone! It also depends on what the object is made of."),
    "heat": dict(title="🔥 Hot and cold: how does heat travel?", experiment=False,
        intro="Heat can travel through objects. Through some materials it goes very fast, through others very slowly!",
        missions=[
            CH("Show me a good spoon to stir HOT soup without burning your fingers 🍲", [("conducts_heat", False)], "Grandma's wooden spoon is perfect for this!"),
            CH("Show me something that would get HOT quickly if left in the sun ☀️", [("conducts_heat", True)], "Think of shiny things: keys, spoons, pots..."),
            CH("Show me something that feels COLD when you touch it 🥶", [("feels_cold", True)], "Touch a metal spoon, a glass or a stone..."),
            CH("Show me something that keeps you WARM in winter 🧣", [("keeps_warm", True)], "A scarf, a blanket, a teddy bear..."),
        ],
        conclusion="🧠 Metal is a CONDUCTOR: heat runs through it very fast. That's why a metal spoon burns your fingers, "
                   "and why metal feels cold: it steals the heat of your hand! Wood, plastic and fabric are INSULATORS: "
                   "heat goes through them slowly. That's why winter clothes are made of fabric."),
    "light": dict(title="💡 Light, shadows and reflections", experiment=False,
        intro="Light travels in straight lines. Some materials let it pass through, some block it, some bounce it back!",
        missions=[
            CH("Show me something you can SEE THROUGH 🔍", [("transparent", True)], "Look at windows, glasses, jars..."),
            CH("Show me something that BLOCKS the light and makes a shadow 🌑", [("transparent", False)], "Almost everything around you! Wood, metal, fabric..."),
            CH("Show me something SHINY that reflects the light ✨", [("shiny", True)], "A spoon, a mirror, a glass..."),
            CH("Show me something that does NOT shine at all 🧱", [("shiny", False)], "Fabric, paper, wood..."),
        ],
        conclusion="🧠 Glass is TRANSPARENT: light goes through it. Wood or fabric are OPAQUE: they block the light and make a shadow. "
                   "Smooth surfaces like metal REFLECT light, like a mirror. Rough surfaces scatter it in all directions."),
    "motion": dict(title="⚽ What rolls, what slides?", experiment=False,
        intro="When you push something, it can roll or slide. Its SHAPE decides!",
        missions=[
            CH("Show me something that can ROLL ⚽", [("round", True)], "Round things: a ball, an orange, a cup on its side..."),
            CH("Show me something that SLIDES but does not roll 📖", [("flat", True)], "Things with a flat side: a book, a phone, a remote..."),
            CH("Show me something LONG and THIN 📏", [("long", True)], "A spoon, a toothbrush, a carrot..."),
            CH("Show me something ROUND and LIGHT 🍊", [("round", True), ("light", True)], "A fruit, a cup..."),
        ],
        conclusion="🧠 Round objects ROLL: they touch the ground at only one small point. Flat objects SLIDE: their whole side rubs "
                   "on the ground. This rubbing is called FRICTION, and it slows things down. That's why wheels are round!"),
    "water": dict(title="💧 Water: soak it up or keep it out?", experiment=False,
        intro="Some materials drink water like a sponge, others never let it in. Let's explore!",
        missions=[
            CH("Show me something that SOAKS UP water 🧻", [("absorbs", True)], "What do you use to dry your hands? A towel, a tissue..."),
            CH("Show me something WATERPROOF that water cannot get into ☔", [("absorbs", False)], "Plastic, glass, metal..."),
            CH("Show me something WATERPROOF that also FLOATS 🚤", [("absorbs", False), ("floats", True)], "An empty plastic bottle, a ball..."),
            CH("Show me something SOFT that soaks up water 🧽", [("soft", True), ("absorbs", True)], "A towel, a sock, a T-shirt..."),
        ],
        conclusion="🧠 Fabric and paper are full of tiny holes: water gets in and stays there, that's ABSORPTION. "
                   "Plastic, glass and metal have no holes: they are WATERPROOF. That's why raincoats are made of plastic "
                   "and towels of fabric!"),
    "electricity": dict(title="⚡ Electricity", experiment=False,
        intro="Electricity makes many objects work. It can flow through some materials, but not through others!",
        missions=[
            CH("Show me an object that needs ELECTRICITY to work 🔌", [("uses_elec", True)], "A phone, a TV, a remote, a clock..."),
            CH("Show me an electric object you can hold in ONE hand 📱", [("uses_elec", True), ("light", True)], "A phone, a remote, a computer mouse..."),
            CH("Show me a material electricity can flow through (a CONDUCTOR) 🔩", [("conducts_elec", True)], "Wires inside cables are made of metal..."),
            CH("Show me a material that protects us from electricity (an INSULATOR) 🧤", [("conducts_elec", False)], "Plugs and cables are covered with plastic..."),
        ],
        conclusion="🧠 Metal is a CONDUCTOR: electricity flows through it, that's why wires are made of copper. "
                   "Plastic, wood and glass are INSULATORS: they block electricity, that's why cables are covered with plastic. "
                   "⚠️ Never touch plugs or wires: electricity is dangerous!"),
    "nature": dict(title="🌱 Natural or made by humans?", experiment=False,
        intro="Some things come straight from nature. Others were invented and made by people in factories!",
        missions=[
            CH("Show me something NATURAL, that nobody made 🌿", [("natural", True)], "Something you find as it is in nature: a fruit, a vegetable, a leaf, a stone..."),
            CH("Show me something MADE BY HUMANS 🏭", [("natural", False)], "Almost everything in your house: a cup, a vase, a toy, a spoon..."),
            CH("Show me something that comes from a TREE 🌳", [("from_trees", True)], "Wood, paper, a book, an apple..."),
            CH("Show me something that was once ALIVE 🍂", [("once_alive", True)], "Wood was a tree, paper was a tree, fruits grew on plants..."),
        ],
        conclusion="🧠 Fruits, leaves and stones are NATURAL: we find them as they are. Most objects at home are MADE BY HUMANS: "
                   "some from natural materials (a wooden spoon comes from a tree), others from materials people invented: "
                   "sand becomes glass, clay becomes ceramic, oil becomes plastic. Everything around us started in nature!"),
    "recycling": dict(title="♻️ Recycling: help the planet!", experiment=False,
        intro="Many objects can get a second life if we put them in the right bin!",
        missions=[
            CH("Show me something that can be RECYCLED ♻️", [("recyclable", True)], "Paper, glass bottles, metal cans, plastic bottles..."),
            CH("Show me something for the PAPER bin 📦", [("paper_bin", True)], "A newspaper, a cardboard box, an old notebook..."),
            CH("Show me something that goes in the COMPOST 🍌", [("compost", True)], "Fruit and vegetable leftovers..."),
            CH("Tricky! Show me something that must NOT go in the glass bin 🍽️", [("recyclable", False)], "A ceramic mug or plate..."),
        ],
        conclusion="🧠 Recycling turns old objects into new ones: old paper becomes new paper, glass is melted into new bottles. "
                   "Food scraps become COMPOST, a soil that helps plants grow. Ceramic looks like glass, but it spoils glass recycling!"),
    "strength": dict(title="💪 Strong, fragile, bendy or stiff?", experiment=False,
        intro="Materials behave differently when you drop them or try to bend them!",
        missions=[
            CH("Show me something FRAGILE that could break if it falls 💔", [("breakable", True)], "A glass, a mug, a plate... (be careful!)"),
            CH("Show me something STRONG that won't break if you drop it 🛡️", [("breakable", False)], "Metal, wood, plastic objects..."),
            CH("Show me something you can BEND or FOLD 📄", [("bendable", True)], "Paper, fabric, a towel..."),
            CH("Show me something STIFF that does not bend 🪵", [("bendable", False)], "A metal spoon, a wooden stick, a glass..."),
        ],
        conclusion="🧠 Glass and ceramic are BRITTLE: hard, but they shatter. Metal and wood are STRONG. Paper and fabric are "
                   "FLEXIBLE: they bend without breaking. Engineers choose the right material for each job!"),
    "food": dict(title="🍎 Food from plants", experiment=False,
        intro="Many of the foods we eat grow on plants. Some are fruits, some are vegetables!",
        missions=[
            CH("Show me something you can EAT 🍽️", [("food", True)], "A fruit, a vegetable, a sandwich..."),
            CH("Show me a FRUIT 🍌", [("fruit", True)], "A banana, an apple, an orange..."),
            CH("Show me a VEGETABLE 🥕", [("vegetable", True)], "A carrot, broccoli..."),
            CH("Show me a fruit that FLOATS 🍏🛟", [("fruit", True), ("floats", True)], "Apples and oranges are full of tiny air pockets..."),
        ],
        conclusion="🧠 A FRUIT grows from a flower and carries the seeds of the plant (apple, orange, banana). "
                   "A VEGETABLE is another part of the plant: a root (carrot), flowers (broccoli) or leaves (salad)."),
}


def lessons_summary():
    return [{"key": k, "title": L["title"], "intro": L["intro"], "missions": len(L["missions"]),
             "experiment": L["experiment"]} for k, L in LESSONS.items()]
