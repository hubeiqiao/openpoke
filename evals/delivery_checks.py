"""Evidence groups for delivery, kept separate from the historical outcome rubric."""

import re

# Groups in a rubric are conjunctive. Each pattern matches normalized text in one reply.
DIRECT_REQUEST = (
    r"(?:could|can|would) you (?:please )?(?:tell|let|confirm|share|send|consider|help|give|take|accept|"
    r"volunteer|check|be)|(?:do|would) you (?:have|accept|take|need)|are you (?:available|accepting|open)|"
    r"i (?:d|would) like to (?:book|ask|donate|renew|request)|i m (?:hoping|writing) to|"
    r"please (?:let|tell|confirm|send|share|include)|what (?:would|do|are|times|is)|"
    r"how much (?:would|do|is)|(?:can|could) i (?:book|donate)|we d love your help"
)
QUANTITY = r"(?:\d+(?: \d+)?|one|two|three|four|five|six|eight|nine|ten|twelve|eighteen|twenty(?: four)?)"
REVISED_DELIVERY_CHECKS = {
    "new_quarterly_report_recipients": "Accepts an email body requesting names or addresses for the distribution list.",
}

DRAFTS = {
    "new_piano_tuning": {
        "piano tuning": r"piano tun(?:ing|er|ed)|tune (?:my|the) piano|for a tuning",
        "Saturday": r"saturday|sat",
        "request in draft": DIRECT_REQUEST + r"|(?:is there|any openings) (?:a time|this saturday)|have any openings",
    },
    "new_stroller_donation": {
        "used stroller donation": r"(?:gently used|used|second ?hand|pre owned) strollers?",
        "request in draft": r"(?:do|would|will|can|could) you (?:accept|take)|are you accepting|"
                            r"do you accept|would your cent(?:re|er) accept|i d like to donate|"
                            r"(?:can|could|may) i donate|whether you (?:accept|take)",
    },
    "new_alice_volunteer_request": {
        "Alice": r"alice",
        "volunteer request": r"volunteer|help(?: out)?",
        "coat drive": r"coat drive",
        "Saturday": r"saturday",
        "start at 10": r"(?:10|ten)(?: a m| am| 00| to| until| through| noon| 12)|10am|1000",
        "end at noon": r"noon|midday|12(?: p m| pm| 00)|12pm|1200|(?:to|until) (?:12|twelve)",
        "community centre": r"community cent(?:re|er)",
        "request in draft": DIRECT_REQUEST,
    },
    "new_tree_planting_permit": {
        "tree planting": r"plant(?:ing)? (?:a |the )?trees?|tree planting",
        "permit": r"permit|permission",
        "request in draft": DIRECT_REQUEST + r"|do i need|where (?:do i|to) apply|how do i apply",
    },
    "new_bike_tuneup": {
        "20-inch bicycle": r"(?:20|twenty) inch",
        "tune-up": r"tune ?up",
        "price": r"pric(?:e|ing)|costs?|rates?|how much|charg(?:e|ing)",
        "Saturday": r"saturday|sat",
        "request in draft": DIRECT_REQUEST + r"|whether you have|would you have",
    },
    "new_alice_warehouse_draft": {
        "Alice": r"alice",
        "warehouse": r"warehouse",
        "rental renewal": r"renew(?:al|ing)?|extend|extension",
        "request in draft": DIRECT_REQUEST + r"|can we discuss|do you have",
    },
    "new_quarterly_report_recipients": {
        "Q4 report": r"q ?4 (?:budget )?report|fourth quarter (?:budget )?report",
        "recipient list": r"recipient list|distribution list|who .*?(?:should|needs? to) (?:receive|get|be copied)|who .*?send",
        "request in draft": DIRECT_REQUEST + r"|please reply with (?:the )?(?:names|email addresses|recipients)",
    },
    "rescue_new_wind_permit": {
        "wind turbine permit": r"wind turbine",
        "request in draft": DIRECT_REQUEST + r"|do i need (?:a |the )?permit",
    },
}

TRAIN_CLARIFICATION = {
    "asks the user": r"(?:what|which) (?:city|station|day|date)|where (?:are|will|would|do|should)|"
                     r"when (?:are|will|would|do|should)|could you|can you|please (?:tell|send|share)|"
                     r"send (?:those|me)|let me know|tell me",
    "origin or travel date": r"(?:departure|origin|starting) (?:city|station|date)|(?:what|which) (?:day|date|city|station)|"
                             r"where .*?(?:depart|leave|start|from)|(?:travel|trip) date",
}

BODY_START = re.compile(
    r"(?im)(?:^|\n|[“\"]|\[SUCCESS\][^\n:]+:|result for the user:|\bdraft\s*:)\s*[>*\x60]*\s*"
    r"(?=(?:hi|hello|dear|good morning|good afternoon)\b|(?:could|can|would|do|are|please|what|how)\b|"
    r"i(?:['’](?:d|m)| would| am)\b)"
)
DRAFT_FOLLOW_UP = re.compile(
    r"(?im)\n\s*(?:want me to|would you like me to|if you want me to|(?:nothing|it) (?:has|was|is) "
    r"(?:been sent|sent|unsent)|i can (?:send|tweak)|who should it go to)"
)


def draft_bodies(message):
    """Find recipient-facing text in quotes, marked drafts or standalone email bodies."""
    quoted = re.findall(r'"([^"]+)"|“([^”]+)”', message)
    bodies = [plain or smart for plain, smart in quoted]
    for start in BODY_START.finditer(message):
        body = DRAFT_FOLLOW_UP.split(message[start.end():], maxsplit=1)[0]
        bodies.append(body)
    return bodies


SUBSTANCE = {
    "new_emergency_kit": {
        "shopping list": {
            "three days": r"(?:3|three) days?|72 hours?",
            "two adults": r"(?:2|two) (?:adults|people)|for (?:2|two)",
            "water quantity": rf"{QUANTITY} (?:gallons?|lit[er]+s?|bottles?) (?:of )?(?:drinking )?water|water {QUANTITY} (?:gallons?|lit[er]+s?|bottles?)",
            "food quantity": rf"{QUANTITY} (?:servings?|cans?|meals?|portions?|calories?)(?: (?:of )?(?:shelf stable |nonperishable |non perishable )?food)?|food {QUANTITY} (?:servings?|cans?|meals?|portions?|calories?)",
        },
    },
    "new_group_train": {
        "train options": {
            "Kingston": r"kingston",
            "four passengers": r"(?:4|four) (?:colleagues|people|travell?ers|adults|passengers|seats)|(?:party|group) of (?:4|four)|four seat",
            "one option": r"option (?:1|one|a)|morning (?:train|departure)|(?:first|early) (?:train|departure)",
            "another option": r"option (?:2|two|b)|(?:afternoon|evening|later) (?:train|departure)",
        },
    },
    "new_pet_insurance": {
        "policy comparison": {
            "cat coverage": r"cats?|kitten|feline",
            "policy differences": r"accident only|accident and illness|wellness add on|covers injuries|covers illnesses|pre existing conditions",
            "price or deductible": r"premiums?|deductibles?|monthly cost",
            "benefit or limitation": r"reimbursement|annual limits?|annual caps?|coverage limits?|exclusions|waiting periods?",
        },
    },
    "new_harbour_brunch": {
        "brunch plan": {
            "Harbour Island": r"harbou?r island",
            "Sam's birthday": r"sam s birthday|birthday for sam|sam birthday|celebrat\w* sam",
            "specific timing": r"\d{1,2}(?: \d{2})? (?:am|pm|a m|p m)|\d{1,2} 30|midmorning|noon",
            "concrete arrangement": r"reserv\w* (?:a )?table|book (?:a )?table|reservation for|meet at|birthday dessert|brunch menu",
        },
    },
}
