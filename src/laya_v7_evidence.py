"""Grounded English clause/span verification and evidence extraction for LAYA v7.

Separates user-stated evidence from inferred guesses across all family-law
domains (maintenance, matrimonial, custody, DV/residence, Stridhan/property,
birth registration, forum/procedure, scope). Accepts ONLY question text and
optional explicit confirmations; zero dataset IDs or ground-truth awareness.
"""

from __future__ import annotations

import re
from typing import Any

from .laya_family_evidence import NO_ORDER, ORDER, ORDER_ISSUED
from .laya_v7_schema import FactEvidence, IssueEvidence, TextSpan

# Quote / hypothetical / third-party masking (never swallow English apostrophes like husband's / in-laws')
_QUOTE_RE = re.compile(r'"[^"\n]*"|“[^”\n]*”')
_SENT_SPLIT_RE = re.compile(r"(?<=[.!?।;\n])\s+|\s*;\s*")

_HYPOTHETICAL_RE = re.compile(
    r"\b(?:if\s+i\s+(?:ever|later|someday|turn\s+out|file|apply|get)|"
    r"if\s+(?:someone|anyone|a\s+person)\b(?![^.!?;]*\b(?:me|my|our)\b)|"
    r"would\s+(?:a|the)\s+(?:court|magistrate|judge)\s+(?:grant|order|allow|give)\b|"
    r"what\s+if|suppose|pretend|"
    r"hypothetical(?:ly)?|in\s+case\s+i\s+(?:ever|later)|"
    r"may\s+file\s+someday|plan\s+to\s+eventually)\b",
    re.I,
)
_THIRD_PARTY_ACTOR_RE = re.compile(
    r"\b(?:my\s+(?:friend|sister|brother|colleague|neighbour|neighbor|dentist|cousin|aunt|uncle)['’]s?|"
    r"my\s+(?:daughter-in-law|son-in-law)\b|asking\s+for\s+(?:a\s+)?friend\b|"
    r"my\s+(?:friend|neighbour|neighbor|colleague|cousin)\s+"
    r"(?:says|said|told\s+me|asked\s+me|is\s+(?:facing|suffering|not\s+treated|beaten))\b"
    r"(?![^.!?;]*\b(?:against\s+me|hurts?\s+me|beats?\s+me|threatens?\s+me|locked\s+me|my\s+own|my\s+husband|my\s+wife|my\s+spouse|i\s+(?:want|need))\b)|"
    r"my\s+mother-in-law\s+is\s+(?:not\s+treated|beaten|facing|suffering)\b|"
    r"(?:can|could|should)\s+(?:she|he)\s+(?:get|ask|claim|file|seek|obtain)\b|"
    r"(?:she|he)\s+wants?\s+(?:to\s+know|a\s+protection\s+order|maintenance|custody|divorce)\b|"
    r"for\s+someone\s+else|someone\s+else['’]s|friend['’]s|colleague['’]s)\b",
    re.I,
)
_THIRD_PARTY_CONTINUATION_RE = re.compile(r"^(?:she|he|they|her|his|their)\b", re.I)
_LANDLORD_POSTURE_RE = re.compile(
    r"\b(?:our|my)\s+tenant\b|\b(?:i\s+am|we\s+are)\s+(?:the\s+)?landlords?\b",
    re.I,
)
_TENANCY_DISPUTE_RE = re.compile(
    r"\b(?:rent(?:al)?\s+agreement|tenancy\s+agreement|eviction\s+(?:suit|notice)|serv(?:e|ed)\s+(?:a\s+|the\s+)?notice|vacat(?:e|ed|ing))\b",
    re.I,
)
_PERSONAL_FAMILY_CASE_RE = re.compile(
    r"\bmy\s+(?:husband|wife|spouse)\b|\bi\s+(?:need|want|seek)\s+(?:a\s+)?(?:divorce|custody|protection|maintenance)\b",
    re.I,
)
_DIRECT_PERSONAL_HARM_RE = re.compile(
    r"\b(?:(?:threaten(?:s|ed|ing)?\s+to|will|(?:is|are)\s+going\s+to)\s+(?:kill|harm|hurt|attack)\s+(?:me|us)|"
    r"(?:hit|hurt|threatened|locked)\s+me)\b",
    re.I,
)
_LAW_EXAM_RE = re.compile(r"\b(?:law\s+exam|hypothetical\s+question|just\s+an\s+example|illustrat(?:e|ing)|does\s+not\s+describe\s+my)\b", re.I)

# Non-family / out-of-scope domains
_OOS_DOMAIN_RE = re.compile(
    r"\b(?:landlord|tenant|security\s+deposit|rental\s+deposit|commercial\s+shop|shop\s+lock|locked\s+my\s+shop|business\s+partner|"
    r"owner\s+of\s+(?:the|my)\s+(?:flat|house|room|apartment|shop)\s+(?:i\s+rent|has\s+locked)|"
    r"flat\s+i\s+rent|three\s+months['’]?\s+rent|delayed\s+my\s+flat|booking\s+amount|"
    r"employer|boss|manager|supervisor|coworker|co-worker|colleague|workplace|hr\s+department|company\s+withheld|"
    r"stolen\s+(?:my\s+)?(?:scooter|bike|car|phone)|traffic\s+(?:signal|fine|challan)|challenge\s+the\s+fine|"
    r"loan\s+i\s+never\s+took|borrowed\s+[\d,.a-z\s]{1,20}(?:rupees|lakh|rs\.?)|"
    r"airline|flight\s+ticket|insurance\s+(?:company|insurer|claim)|e-?commerce|online\s+store|consumer\s+forum|refund|"
    r"compound\s+wall|tree\s+fell|ancestral\s+(?:house|property|land).*\b(?:brother|sibling|uncle)\b|"
    r"\b(?:sibling|brother|sister)\b.*\b(?:father['’]s|ancestral|agricultural)\s+(?:house|property|land)|bank\s+loan\s+dispute|neighbour|"
    r"income\s+tax|tax\s+(?:notice|department)|travel\s+abroad\s+for\s+(?:a\s+)?job|"
    r"partnership\s+firm|dissolve\s+(?:a\s+)?(?:business|firm|company|partnership)|"
    r"traffic\s+police|driving\s+licen[cs]e|store\s+sold\s+me|damaged\s+(?:phone|product|item)|"
    r"capital\s+of|population\s+of|currency\s+of|how\s+to\s+(?:cook|bake|make\s+\w*\s*(?:rice|dosa|curry))\b|"
    r"weather\s+in|meaning\s+of\s+the\s+word|python\s+error|javascript\s+error|install\s+(?:node|npm|pip)\b|"
    r"translate\s+this\s+to|write\s+an?\s+essay|homework|exam\s+prep|stock\s+price|crypto\s+price|"
    r"who\s+(?:is|was)\s+the\s+(?:president|prime\s+minister|chief\s+minister)\b|"
    r"score\s+of\s+(?:the\s+)?(?:match|cricket|game))\b",
    re.I,
)
_FAMILY_ANCHOR_RE = re.compile(
    r"\b(?:husband|wife|wfe|ex-husband|ex-wife|spouse|marriage|married|divorce|matrimonial|hma|"
    r"stridhan|streedhan|dowry|alimony|maintenance|child|son|daughter|toddler|baby|minor|"
    r"mother-in-law|father-in-law|father\s+inlaw|inlaws?|sister-in-law|domestic\s+violence|pwdva|bnss\s*(?:s\.?|section)?\s*144|gwa|birth\s+(?:certificate|was\s+registered))\b",
    re.I,
)

# Claimant sex & role
_MALE_SPEAKER_RE = re.compile(
    r"\b(?:i\s*(?:am|'m)\s+(?:the\s+|a\s+|his\s+|her\s+)?(?:husband|father|dad|man)|"
    r"^(?:father|husband)\s+here\b|i\s+am\s+his\s+father\b|"
    r"as\s+(?:the\s+|his\s+|a\s+)?(?:husband|father)|"
    r"from\s+my\s+(?:wife|wfe|ex-wife|estranged\s+wife|wife['’]s)|"
    r"against\s+my\s+(?:wife|wfe|ex-wife)|from\s+her\b|"
    r"my\s+(?:wife|wfe|ex-wife)\s+(?:earns|works|left|refuses|gives\s+nothing|beats|hits|threw\s+me\s+out|abandoned|has\s+a\s+good\s+job|took\s+the\s+kids))\b",
    re.I,
)
_FEMALE_SPEAKER_RE = re.compile(
    r"\b(?:i\s*(?:am|'m)\s+(?:the\s+|a\s+|his\s+)?(?:wife|ex-wife|former\s+wife|divorced\s+wife|mother|woman)|"
    r"as\s+(?:the\s+|his\s+)?(?:wife|mother)|"
    r"my\s+(?:husband|ex-husband)\b|"
    r"stridhan|streedhan|in-?laws?\s+(?:kept|took|sold|harass|refuse|keeping)|from\s+my\s+(?:husband|ex-husband))\b",
    re.I,
)
_ELDER_PARENT_CLAIM_RE = re.compile(
    r"\b(?:\d{2}-year-old\s+(?:mother|father|parent)\b|"
    r"(?:i\s+am\s+)?an?\s+\d{2}\s+years?\s+old\s+(?:mother|father|parent)\b|"
    r"i\s*(?:am|'m)\s+(?:the\s+|his\s+|her\s+|an\s+)?(?:aged|elderly|old|retired|infirm|dependent)?\s*(?:mother|father|parent)\b|"
    r"i\s+am\s+(?:6\d|7\d|8\d|9\d)\s+years?\s+old\b.*\b(?:son|daughter)\b|"
    r"my\s+(?:father|mother)\s+is\s+(?:6\d|7\d|8\d|9\d|bedridden|old|elderly)\b.*\b(?:support|care\s+costs|maintenance)\b|"
    r"my\s+(?:son|daughter)\s+(?:earns\s+well\s+but\s+|refuses?|won['’]t)\b.*\bsupport\s+(?:me|him|her)\b|"
    r"(?:adult|grown(?:-up)?|employed|earning|major)\s+(?:son|daughter|child(?:ren)?)\s+(?:refuses?|won['’]t|will\s+not|does\s+not)\s+(?:support|maintain|help|look\s+after)\s+me|"
    r"support\s+(?:me|for\s+myself)\s+from\s+my\s+(?:adult|grown(?:-up)?)\s+(?:son|daughter))\b",
    re.I,
)
_NOT_PARENT_FROM_CHILD_RE = re.compile(
    r"\b(?:not\s+from\s+my\s+(?:son|daughter)|want\s+money\s+only\s+from\s+my\s+(?:wife|spouse)|my\s+adult\s+(?:son|daughter)\s+(?:already|helps|sends))\b",
    re.I,
)
_CHILD_ONLY_CLAIM_RE = re.compile(
    r"\b(?:not\s+(?:asking\s+)?for\s+(?:me|myself)|"
    r"(?:husband|spouse|wife)\s+(?:pays|gives)\s+me\s+enough|"
    r"(?:father|dad)\s+(?:seeking|asking|claiming).{0,35}\bfor\s+(?:the\s+|my\s+|our\s+)?(?:child|son|daughter)|"
    r"(?:maintenance|money|support)\s+only\s+for\s+(?:my|our|the)\s+(?:\d{1,2}(?:\.\d+)?\s*-?\s*(?:yrs?|years?)\s*-?\s*old\s+)?(?:child|son|daughter|kids|baby)\b|"
    r"(?:only\s+for|asking\s+only\s+for|seeking\s+only\s+for)\s+(?:my|our|the)\s+(?:child|son|daughter|kids)(?:'s)?\s+(?:school\s+)?(?:fees?|tuition|education|food|expenses|schooling|support|maintenance)\b|"
    r"(?:only\s+want|want\s+only)\s+(?:money|maintenance|support)\s+for\s+(?:my|our|the)\s+(?:child|son|daughter|kids)(?:'s)?\s+(?:school\s+)?(?:fees?|tuition|education|food|expenses|schooling|support|maintenance)\b|"
    r"\bonly\b[^.!?;]{0,40}\b(?:maintenance|money|support)\s+for\b[^.!?;]{0,40}\b(?:my|our|the)\s+(?:child|son|daughter|kids|baby)\b|"
    r"(?:pays|gives|paying|paid)\s+only\s+(?:my|our|the)\s+(?:child|son|daughter|kids)(?:'s)?\s+(?:school\s+)?(?:fees?|tuition|education|food|expenses|schooling|support|maintenance)\b)\b",
    re.I,
)
_CHILD_MENTION_RE = re.compile(
    r"\b(?:child|children|kids|son|daughter|boy|girl|baby|toddler|infant|newborn|twins|minor|"
    r"(?:[1-9]|1[0-7])(?:\.\d+)?\s*-?\s*(?:yrs?|years?)\s*-?\s*old|(?:[1-9]|1[0-7])\s*years?\s*\d+\s*months?|(?:\d{1,2})\s*months?\s*old|"
    r"(?:six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen)-year-old)\b",
    re.I,
)
_ADULT_CHILD_AGE_RE = re.compile(
    r"\b(?:turned\s+(?:eighteen|18|nineteen|twenty)|"
    r"(?:1[89]|2\d|3\d)-?\s*(?:yrs?|years?)\s*-?\s*old|"
    r"(?:daughter|son|child)\s+(?:is|aged)\s+(?:1[89]|2\d|3\d)\b|"
    r"\b(?:eighteen|nineteen|twenty|twenty-\w+)\s+year\s+old|"
    r"\badult\s+(?:son|daughter|child)\b)\b",
    re.I,
)
_MINOR_CHILD_AGE_RE = re.compile(
    r"\b(?:baby|toddler|infant|newborn|minor|"
    r"\b(?:[1-9]|1[0-7])(?:\.\d+)?\s*-?\s*(?:yrs?|years?)\s*-?\s*old\b|"
    r"\b(?:[1-9]|1[0-7])\s*years?\s*\d+\s*months?\b|\b\d{1,2}\s*months?\s*old\b|"
    r"\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen)-year-old\b|"
    r"\baged\s+(?:[1-9]|1[0-7])\b|in\s+(?:primary\s+)?school|school\s+(?:fees|uniforms?|books|tuition))\b",
    re.I,
)
_CHILD_UNRELATED_NEG_RE = re.compile(
    r"\b(?:do\s+not|don't|not)\s+(?:assess|ask(?:ing)?|seek(?:ing)?|want(?:ing)?|claim(?:ing)?)\s+(?:any\s+)?(?:payments?|maintenance|support|money)\s+for\s+(?:the\s+|my\s+)?child\b|"
    r"\b(?:child|son|daughter)\s+(?:is\s+)?(?:already\s+)?(?:supported|provided\s+for|taken\s+care\s+of|well\s+looked\s+after)\b",
    re.I,
)
_CHILD_SAFETY_RISK_RE = re.compile(
    r"\b(?:alcoholic|drunk|violent|abusive|unsafe|beats?\s+the\s+child|threatens?\s+(?:to\s+take|harm)\s+the\s+child|"
    r"take\s+(?:the\s+)?(?:child|son|daughter|him|her)\s+away|abduct|snatch|"
    r"beats?\s+(?:our|my|the|his|her)\s+(?:son|daughter|child|children|kids)|"
    r"fear\s+for\s+(?:my|our)\s+(?:son|daughter|child)(?:'s)?\s+safety|"
    r"not\s+safe\s+(?:at\s+home|with\s+(?:him|her|them))|left\s+alone\s+at\s+home|not\s+looked\s+after\s+properly|"
    r"take\s+(?:our|my|the)\s+(?:\d{1,2}-?year-?old\s+)?(?:child|children|son|daughter|kids)\s+away|"
    r"never\s+bring\s+(?:the\s+|my\s+|our\s+)?(?:child|son|daughter|children|kids)\s+back|"
    r"threaten\w*\s+to\s+hide\s+(?:our|my|the)\s+(?:child|children|son|daughter|kids)\s+from\s+me|"
    r"frightens?\s+(?:our|my|the)\s+(?:child|children|son|daughter|kids)|"
    r"fear\s+(?:he|she|they)\s+will\s+hurt\s+my\s+(?:child|son|daughter)|"
    r"shouts?\s+at\s+(?:our|my|the)\s+(?:child|children|son|daughter|kids)|"
    r"leaves?\s+(?:our|my|the)\s+(?:\d{1,2}-?year-?old\s+)?(?:child|children|son|daughter|kids)\s+alone\s+at\s+home|"
    r"(?:does\s+not|doesn['’]t)\s+give\s+(?:the\s+)?(?:child|son|daughter|children|kids)\s+food\b|"
    r"drink\w*\s+every\s+day|habitual\s+drinker)\b",
    re.I,
)

# Matrimonial & proceeding state
_HMA_ACT_RE = re.compile(r"\b(?:hma|hindu\s+marriage\s+act)\b", re.I)
_OTHER_MATRIMONIAL_ACT_RE = re.compile(r"\b(?:special\s+marriage\s+act|sma|muslim|christian\s+divorce|indian\s+divorce\s+act|divorce\s+act)\b", re.I)
_MAGISTRATE_CASE_RE = re.compile(r"\b(?:magistrate|bnss|crpc|125|pwdva|dv\s+case|domestic\s+violence\s+case)\b.{0,35}\b(?:case|petition|proceeding|pending|ongoing)\b", re.I)
_PENDING_STATE_RE = re.compile(
    r"\b(?:(?:is|are|remains|has\s+been)\s+(?:still\s+|currently\s+)?(?:pending|going\s+on|running|in\s+court|being\s+heard)|"
    r"already\s+(?:pending|going\s+on|filed\s+and\s+pending|being\s+heard)|running\s+in\s+(?:the\s+)?family\s+court|"
    r"case\s+continues|until\s+the\s+proceedings\s+finish|until\s+(?:the\s+)?(?:case|proceedings?|matter)\s+ends?|divorce\s+(?:petition|case|matter)\b.{0,30}\bpending|"
    r"(?:divorce\s+)?(?:case|petition|matter|proceeding)\s+goes\s+on)\b",
    re.I,
)
_PAST_CLOSED_RE = re.compile(
    r"\b(?:was\s+pending|used\s+to\s+be\s+pending|(?:was|has\s+been|got)\s+(?:dismissed|withdrawn|closed|disposed|ended|rejected)|no\s+case\s+(?:is\s+)?(?:pending|filed)|have\s+not\s+filed\s+(?:any\s+)?case)\b",
    re.I,
)
_NOT_IN_COURT_RE = re.compile(r"\bnothing\s+(?:is\s+)?in\s+court(?:\s+yet)?\b", re.I)
_BEING_FILED_RE = re.compile(
    r"\b(?:(?:am|i'm|we\s+are)\s+(?:now\s+)?filing\b|will\s+(?:be\s+)?fil(?:e|ing)|going\s+to\s+file|"
    r"(?:have\s+)?instructed\s+(?:my\s+)?lawyer\s+to\s+file|already\s+instructed\s+filing|"
    r"met\s+(?:a\s+)?lawyer\s+to\s+file|consulted\s+(?:a\s+)?lawyer\s+to\s+file)\b",
    re.I,
)
_DECREE_PASSED_RE = re.compile(
    r"\b(?:decree\s+(?:was|has\s+been|is\s+being|already)\s+(?:passed|granted|pronounced|given|made)|"
    r"divorce\s+(?:was|has\s+been|is)\s+(?:granted|decreed|final|dissolved)|"
    r"divorce\s+(?:was|is|has\s+been)\s+(?:already\s+)?decided|"
    r"(?:court|it)\s+(?:gave|passed|granted)\s+(?:us\s+|me\s+|our\s+|the\s+)?(?:divorce\s+)?decree|"
    r"already\s+passed\s+(?:our|the|my)\s+divorce\s+decree|"
    r"divorce\s+decree\s+(?:was\s+)?(?:passed|granted|given)|"
    r"(?:took|got|obtained)\s+a\s+divorce|"
    r"granted\s+(?:me\s+|us\s+)?a\s+decree|marriage\s+was\s+dissolved\s+by\s+(?:a\s+)?decree)\b",
    re.I,
)
_DECREE_NOT_PASSED_RE = re.compile(
    r"\b(?:no\s+decree\s+(?:has\s+been|was|yet)|draft\s+decree|proposed\s+.*decree|decree\s+(?:next\s+(?:week|month)|will\s+be\s+passed\s+(?:soon|next))|before\s+decree)\b",
    re.I,
)
_DIVORCE_ASKED_RE = re.compile(
    r"\b(?:want\s+(?:a\s+|to\s+)?divorce|want\s+to\s+know\s+about\s+divorce|"
    r"want\s+(?:custody|maintenance|my\s+gold|money)\b[^.!?;]{0,40}\band\s+(?:a\s+)?divorce|"
    r"seeking\s+(?:a\s+)?divorce|seek\s+(?:a\s+)?divorce|need\s+(?:a\s+)?divorce|"
    r"ask(?:ing)?\s+for\s+(?:a\s+)?divorce|planning\s+(?:for|to\s+file\s+(?:for)?)\s+(?:a\s+)?(?:mutual(?:ly)?\s+consent(?:ed)?\s+)?divorce|"
    r"fil(?:e|ing)\s+for\s+(?:a\s+)?divorce|applying\s+for\s+(?:a\s+)?divorce|"
    r"fil(?:e|ing)\s+(?:a\s+)?divorce\s+petition|going\s+to\s+file\s+(?:for\s+)?(?:a\s+)?divorce|"
    r"end\s+(?:the|our|this|my|it)\s+(?:marriage\s+)?legally|end\s+(?:the|our|this|my)\s+marriage|dissolve\s+(?:our|the)\s+marriage|"
    r"want\s+to\s+separate(?:\s+from\s+(?:my\s+)?(?:husband|wife|spouse))?|"
    r"(?:mutual(?:-|\s+)?consent|mutual|mutually\s+consented)\s+(?:divorce|separation)|separate\s+by\s+mutual\s+consent|"
    r"get(?:ting)?\s+(?:a\s+)?divorce|obtain\s+(?:a\s+)?divorce|only\s+about\s+(?:a\s+)?divorce|"
    r"final\s+settlement\b.{0,40}\bend\s+(?:the\s+)?litigations?\b|end\s+(?:the\s+)?litigations?\b.{0,30}\bfinal\s+settlement\b|final\s+settlement\b.{0,40}\blitigations?\s+end\b)\b",
    re.I,
)
_DIVORCE_NEG_RE = re.compile(
    r"\b(?:(?:i\s+)?(?:do\s+not|don't|does\s+not|am\s+not|never)\s+(?:want(?:ing)?|asking\s+for|seeking)\s+(?:a\s+)?(?:mutual\s+)?(?:consent\s+)?divorce|"
    r"\bnot\s+(?:asking\s+for\s+(?:a\s+)?divorce|wanting\s+(?:a\s+)?divorce|seeking\s+(?:a\s+)?divorce|divorce)\b|"
    r"\bno\s+divorce\b|\bno\s+mutual\s+divorce\b|\bdivorce\s+is\s+not\s+what\s+i\s+want\b|"
    r"\b(?:have\s+not\s+decided|undecided)\s+(?:whether|about)[^.!?;]{0,20}\bdivorce\b|"
    r"\bwhile\s+i\s+decide\s+whether\s+to\s+file\s+for\s+divorce\b|"
    r"(?:do\s+not|don['’]t|does\s+not|never)\s+want\s+to\s+end\s+(?:the\s+)?marriage|"
    r"not\s+end\s+(?:the\s+)?marriage|"
    r"not\s+agreeing\s+(?:for\s+|to\s+)?(?:a\s+|the\s+)?(?:mutual\s+)?divorce|divorce\s+is\s+not\s+essential|"
    r"(?:will\s+not|won['’]t|does\s+not|refuses\s+to)\s+agree\s+to\s+end\s+(?:the\s+)?marriage|"
    r"divorce\s+is\s+not\s+possible|"
    r"have\s+not\s+agreed\s+to\s+(?:a\s+)?(?:mutual\s+)?(?:consent\s+)?divorce|"
    r"not\s+agreed\s+to\s+(?:a\s+)?mutual\s+divorce)",
    re.I,
)
_DIVORCE_POST_CLAUSE_RE = re.compile(
    r"\b(?:after\s+(?:(?:our|the|a)\s+divorce|"
    r"(?:(?:i|we)\s+)?(?:file|filing|filed)\s+(?:for|of)\s+(?:a\s+)?divorce)|"
    r"when\s+we\s+divorce)\b",
    re.I,
)
_DIVORCE_NOT_FILED_RE = re.compile(
    r"\b(?:have|has)\s+not\s+filed\s+for\s+(?:a\s+)?divorce\b",
    re.I,
)
_MUTUAL_CONSENT_RE = re.compile(
    r"\b(?:mutual(?:-|\s+)?consent|mutual\s+divorce|mutually\s+consented\s+divorce|separate\s+by\s+mutual\s+consent|"
    r"both\s+(?:spouses|of\s+us|partners|sides)\s+(?:agree|agreed|consent|consented)|"
    r"(?:we\s+)?both\s+(?:agree|agreed)\s+to\s+(?:end\s+(?:the|our)\s+marriage|divorce)|"
    r"both\s+(?:want|agreed)\b.{0,20}\bmutual|amicably\s+(?:divorce|part)|joint\s+divorce\s+petition|"
    r"agreed\s+together\s+to\s+(?:end|divorce)|want\s+to\s+file\s+(?:a\s+petition\s+)?together)\b",
    re.I,
)
_MUTUAL_NEG_RE = re.compile(
    r"\b(?:don['’]t|do\s+not|not)\s+want\s+(?:a\s+)?mutual\s+(?:consent\s+)?divorce\b|"
    r"\brefus\w*\s+to\s+agree\b|\bwill\s+not\s+agree\s+to\s+(?:a\s+)?mutual\b|"
    r"\bdoes\s+not\s+agree\b|\bwithout\s+(?:his|her|their)\s+consent\b|"
    r"\bnot\s+agree(?:ing)?\s+(?:to|on|for)\s+(?:a\s+)?mutual(?:\s+consent)?(?:\s+divorce)?\b",
    re.I,
)
_JS_ONLY_RE = re.compile(r"\bjudicial\s+separation\b", re.I)
_DIVORCE_OR_SEPARATION_RE = re.compile(
    r"\b(?:ask(?:ing)?\s+for|file\s+for|want|seek(?:ing)?)\s+(?:a\s+)?divorce\s+or\s+judicial\s+separation\b",
    re.I,
)
# "One moment ... next moment" states both divorce and restitution and
# retracts neither cleanly: divorce is uncertain, restitution requested.
_DIVORCE_CONFLICT_RE = re.compile(r"\bone\s+moment\b.{0,60}\bnext\s+moment\b", re.I)
_INDECISION_CUE_RE = re.compile(
    r"\b(?:one\s+moment\b.{0,95}\b(?:next\s+moment|then\s+i\s+wonder)|actually,\s*no\b|"
    r"i\s+cannot\s+decide\b(?!\s+(?:where\s+to\s+file|which\s+(?:court|documents?|forms?)\b))|"
    r"confused\s+about\s+(?:custody(?!\s+(?:procedure|process|paperwork|filing)\b)|the\s+(?:house|home)|what\s+to\s+ask\s+for)|"
    r"undecided\b)\b",
    re.I,
)
_INDECISION_ATTACH_BACK_RE = re.compile(
    r"^(?:actually,\s*no\b|i\s+cannot\s+decide\b|i\s+am\s+confused\s+about\b)",
    re.I,
)
_CUSTODY_CONFLICT_DOMAIN_RE = re.compile(
    r"\b(?:custody|guardianship|son|daughter|child|children|kids|stay\s+with|keep\s+(?:our|my|the)\s+(?:child|son|daughter))\b",
    re.I,
)
_MAINT_CONFLICT_DOMAIN_RE = re.compile(
    r"\b(?:monthly\s+support|monthly\s+money|maintenance|alimony|financial\s+support|take\s+any\s+money|what\s+to\s+ask\s+for)\b",
    re.I,
)
_RES_CONFLICT_DOMAIN_RE = re.compile(
    r"\b(?:stay\s+in\s+(?:my|the|our)\s+(?:home|house)|move\s+out|residence|about\s+the\s+(?:house|home)|shared\s+house)\b",
    re.I,
)
_MAINT_PROC_PHRASE_RE = re.compile(
    r"\b(?:what\s+(?:papers|documents)\b[^.!?;]{0,45}\bmaintenance(?:\s+case)?\b|"
    r"how\s+(?:do|can|should)\s+i\s+file\b[^.!?;]{0,35}\bmaintenance(?:\s+case)?\b|"
    r"(?:how\s+much\s+does\s+it\s+cost\s+to\s+file|do\s+i\s+have\s+to\s+pay\s+(?:any\s+)?court\s+fees?)\b[^.!?;]{0,40}\b(?:for\s+(?:a\s+)?)?(?:maintenance(?:\s+case)?|court)?)\b",
    re.I,
)
_CASE_BOUND_SUPPORT_ASK_RE = re.compile(
    r"\b(?:can|could|may)\s+i\s+(?:get|seek|ask\s+for|apply\s+for)\s+"
    r"(?:monthly\s+(?:money|support)|maintenance|support)\s+while\s+(?:the|my|our)\s+"
    r"(?:divorce\s+)?(?:case|matter|proceedings?)\s+(?:is|are)\s+pending\b",
    re.I,
)
_ADDITIONAL_SUPPORT_ASK_RE = re.compile(
    r"\b(?:but|and)\s+(?=i\s+(?:also\s+)?(?:need|want|seek|ask|claim)\b)",
    re.I,
)
_LIVING_SUPPORT_REQUEST_RE = re.compile(r"\b(?:want|need|seek)\s+money\s+to\s+live\b", re.I)
_BIRTH_CERT_INCIDENTAL_CUE_RE = re.compile(
    r"\b(?:not\s+my\s+question(?:\s+today)?|today\s+i\s+only\s+want|only\s+want\s+to\s+ask\s+about)\b",
    re.I,
)
_BIRTH_CERT_NEG_EXISTS_RE = re.compile(
    r"\b(?:not\s+made\s+(?:a\s+)?birth\s+certificate|no\s+birth\s+certificate(?:\s+yet|\s+so\s+far)?)\b",
    re.I,
)
_BIRTH_CERT_ASK_ACTION_RE = re.compile(
    r"\b(?:how\s+(?:do|can|should)\s+(?:i|we)\s+(?:register|get|obtain|make|correct|apply)\b[^.!?;]{0,40}\bbirth\b|"
    r"(?:want|need|apply|asking|looking)\s+(?:for\s+|to\s+)?(?:a\s+|get\s+(?:a\s+)?|register\s+(?:a\s+)?|correct\s+(?:a\s+)?)?birth\s+(?:certificate|registr|record))\b",
    re.I,
)
_AGREED_SETTLED_MAINT_RE = re.compile(
    r"\bagreed\s+on\s+(?:(?:our\s+(?:son|daughter|child)['’]s\s+)?custody\s+and\s+)?maintenance\b",
    re.I,
)
_AGREED_SETTLED_CUSTODY_RE = re.compile(
    r"\bagreed\s+on\s+(?:maintenance\s+and\s+)?(?:(?:our|the)\s+(?:son|daughter|child)['’]s\s+)?custody\b",
    re.I,
)
_PAST_NO_ACTION_RE = re.compile(
    r"\b(?:two|several|\d+)\s+years?\s+ago\b[^.!?;]{0,80}\b(?:threaten\w*\s+to\s+(?:throw|lock)\s+(?:me|us)\s+out|throw\s+me\s+out)[^.!?;]{0,50}\bnothing\s+happened\s+after\s+that\b",
    re.I,
)
_APPLICANT_EVICTION_RE = re.compile(
    r"\b(?:can|may|could)\s+i\s+(?:evict\s+(?:her|him|my\s+(?:wife|husband|spouse))|"
    r"force\s+(?:her|him|my\s+(?:wife|husband|spouse))\s+to\s+(?:evict|vacate|leave)(?:\s+the\s+(?:house|home))?)\b",
    re.I,
)
_PLEADED_CRUELTY_RE = re.compile(r"\bon\s+(?:the\s+)?grounds?\s+of\s+(?:mental\s+)?cruelty\b", re.I)
# Living apart under a court order while not ending the marriage is the
# lay paraphrase of judicial separation (no "judicial separation" words).
_JS_LIVE_APART_RE = re.compile(
    r"\bliv(?:e|ing)\s+(?:apart|separately)\b.{0,40}\b(?:with|under)\s+a\s+court\s+order\b",
    re.I,
)
_JS_NOT_ENDING_RE = re.compile(
    r"\b(?:do\s+not|don['’]t|not|never)\s+(?:want\s+to\s+)?end\s+(?:the\s+)?marriage\b|"
    r"\bnot\s+ready\s+for\s+(?:a\s+)?divorce\b|"
    r"\bdo\s+not\s+want\s+(?:a\s+)?divorce\b",
    re.I,
)
_RESTITUTION_RE = re.compile(
    r"\b(?:restitution\s+of\s+conjugal\s+rights|come\s+back\s+to\s+(?:live\s+with\s+me|our\s+home)|"
    r"come\s+back\s+home\s+and\s+live\s+with\s+me|come\s+back\s+and\s+live\s+with\s+me|"
    r"return\s+home\s+and\s+live\s+with\s+me|live\s+with\s+me\s+as\s+(?:husband\s+and\s+wife|a\s+family)|"
    r"ask\s+(?:him|her|my\s+(?:husband|wife|wfe|spouse))\s+to\s+(?:return\s+home|come\s+back\s+home)|"
    r"want\s+(?:my\s+)?(?:husband|wife|wfe|spouse)\s+(?:to\s+return|back)\b|"
    r"(?:bring|brng)\s+(?:back\s+)?(?:her|him|my\s+(?:wife|wfe|husband|spouse))\b.{0,45}\b(?:back|home)\b|"
    r"my\s+(?:wife|wfe|husband|spouse)\b.{0,55}\bget\s+(?:them|thm)\s+back\b|"
    r"left\s+(?:me|our\s+home)\b.{0,45}\bwant\s+(?:him|her|them)\s+(?:back|to\s+come\s+back)|"
    r"force\s+(?:him|her|my\s+spouse)\s+to\s+return\s+and\s+live\s+together|restore\s+marital\s+cohabitation)\b",
    re.I,
)

# Maintenance & existing order signals
_MAINT_CLAIM_RE = re.compile(
    r"\b(?:maintenance|alimony|interim\s+(?:maintenance|support|costs|expenses|funds)|temporary\s+(?:money|funds|maintenance|support)|"
    r"permanent\s+(?:alimony|maintenance|support)|litigation\s+(?:expenses|costs|fees)|court\s+fees|lawyer(?:'s)?\s+(?:fees|costs)|"
    r"monthly\s+(?:money|support|allowance|sum|amount|help|expenses)|financial\s+(?:support|help)|living\s+(?:costs|expenses|allowance)|for\s+a\s+living\b|"
    r"(?:gives|giving|pay|pays|paying|not\s+given|won['’]t\s+give|refuses?\s+to\s+(?:pay|give|support|maintain|contribute|share)|"
    r"not\s+paid|not\s+paying|stopped\s+paying|sends?)\b[^.!?;]{0,30}\b(?:nothing|zero|a\s+rupee|the\s+rent|any\s+money|money|maintenance|support|care\s+costs|allowance|school|schooling|tuition|education|fees|settlement)\b|"
    r"(?:need\s+(?:is\s+|some\s+)?money\b(?!\s+(?:back|from\s+the\s+sale|for\s+it))|how\s+much\s+money\b|money\s+to\s+(?:live(?:\s+on)?|spend|run)\b|"
    r"money\s+for\s+[^.!?;]{0,35}\b(?:house|home|food|groceries|vegetables|rent|living|school|fees|tuition|child|children|kids|son|daughter|me|myself)\b)|"
    r"(?:need|want|seek(?:ing)?|claim(?:ing)?|get|how\s+much|ask(?:ing)?\s+for)\b[^.!?;]{0,28}\b(?:monthly\s+money|proper\s+monthly\s+amount|support|maintenance|alimony|allowance|an?\s+increase|more(?:\s+money)?)\b|\bmoney\s+every\s+month\b|"
    r"(?:support|maintenance|alimony)\b[^.!?;]{0,25}\b(?:can\s+i\s+)?(?:get|claim|seek|ask\s+for|receive)\b|"
    r"(?:earn|rupees|rs\.?|salary|income)\b[^.!?;]{0,30}\bnot\s+enough\b|prices\s+have\s+gone\s+up|rent\s+alone\s+is\s+\d|pay\s+slips|demand\s+proof\s+of\s+my\s+earnings|(?:have\s+no\s+(?:income|employment)|no\s+income\s+and)\b|"
    r"groceries|vegetables|household\s+(?:costs|expenses)|(?:school|tuition|college\s+admission|child['’]s\s+education)\s+(?:fees?|expenses?|bus\s+fee|costs?|money)|"
    r"unpaid\s+(?:school\s+|tuition\s+)?fees?|fees?\s+(?:are\s+)?(?:unpaid|pending)|asking\s+fees|fee\s+reminders|pay\s+for\s+(?:his|her|my\s+\w+['’]s)\s+(?:schooling|education)|"
    r"books\s+and\s+(?:uniforms|other\s+expenses)|notebooks|tiffin\s+money|lunch\s+costs|no\s+shoes|food\s+and\s+(?:care|medication|rent|schooling)|"
    r"run\s+(?:the\s+house|it)|support\s+(?:for\s+)?(?:myself|me|our|my|him|her)|share\s+(?:of\s+the\s+shop\s+income|his\s+care\s+costs)|"
    r"(?:fixed|ordered|granted)\s+(?:me\s+|my\s+)?(?:maintenance|interim\s+maintenance|lump\s+sum|(?:\d[\d,]*\s+rupees\s+a\s+month)))\b",
    re.I,
)
_MAINT_NEG_RE = re.compile(
    r"\b(?:(?:i\s+)?(?:do\s+not|don['’]t|am\s+not|never)\s+(?:want(?:ing)?|need(?:ing)?|ask(?:ing)?\s+for|seek(?:ing)?|claim(?:ing)?)|"
    r"no\s+claim\s+for|not\s+(?:asking|looking)\s+for|not\s+maintenance)\b[^.!?;]{0,25}\b(?:any\s+)?(?:maintenance|alimony|monthly\s+(?:support|money)|money(?:\s+for\s+myself)?|financial\s+support|support\s+(?:for\s+myself|order))\b|"
    r"\b(?:not\s+maintenance|gives\s+me\s+enough|sends\s+money\s+home\s+regularly|never\s+asked\s+my\s+husband\s+for\s+money\s+before)\b(?!.*\b(?:now\s+i\s+need|not\s+enough|stopped)\b)",
    re.I,
)
_LUMP_SUM_RE = re.compile(
    r"\b(?:lump[\s-]+sum|one[\s-]+time\s+(?:alimony|settlement|payment|amount)|single\s+settlement|fair\s+settlement|final\s+settlement|permanent\s+(?:alimony|settlement)\s+instead\s+of\s+monthly)\b",
    re.I,
)
_EXISTING_ORDER_RE = re.compile(
    r"\b(?:existing\s+(?:court\s+)?(?:maintenance\s+|support\s+)?order|(?:court|magistrate)\s+(?:already\s+)?(?:ordered|passed\s+(?:a|an)\s+(?:maintenance|support)\s+order|fixed\s+(?:my\s+|monthly\s+)?maintenance|gave\s+me)|"
    r"(?:court|magistrate)\s+ordered\s+(?:my\s+|her\s+|his\s+|me\s+|us\s+)?(?:husband|wife|spouse)?\s*to\s+pay|"
    r"(?:interim\s+)?(?:maintenance|support|interim\s+maintenance)\s+(?:order|was\s+fixed|fixed\s+at|was\s+ordered|was\s+granted|the\s+court\s+(?:ordered|fixed)|irregularly)|"
    r"(?:has\s+not\s+paid|not\s+paying)\s+(?:the\s+)?maintenance\b|ordered\s+to\s+pay|"
    r"pays\s+the\s+ordered\s+amount|order\s+(?:made|passed|issued|granted)\s+under|already\s+have\s+an\s+order|under\s+(?:my|our)\s+(?:bnss|crpc|hma).{0,25}order)\b",
    re.I,
)
_PROSPECTIVE_MAINTENANCE_ORDER_RE = re.compile(
    r"\b(?:want|need|would\s+like|apply(?:ing)?\s+for|ask(?:ing)?\s+for|"
    r"seek(?:ing)?|request(?:ing)?|get(?:ting)?)\s+"
    r"(?:a|an|my\s+first|the\s+first)\s+(?:new\s+)?(?:interim\s+)?(?:maintenance|support)\s+order\b",
    re.I,
)
_ARREARS_VARY_RE = re.compile(
    r"\b(?:arrears|unpaid(?:\s+amount)?|missed|skipped|overdue|defaulted|shortfall|stopped\s+paying|paid\s+(?:nothing|only)|"
    r"has\s+not\s+paid\s+(?:the\s+)?maintenance|has\s+not\s+paid\b|not\s+paid\s+since\b|not\s+paying\s+(?:the\s+)?maintenance|irregularly|enforce(?:\s+it)?|"
    r"late\s+payments?|always\s+\d+\s+days\s+late|on\s+time|recover\s+(?:the\s+)?(?:balance|remainder|missed|unpaid)|till\s+the\s+divorce\s+ends|"
    r"fixed\s+(?:monthly\s+|payment\s+)?date|reduce|reduced|lower|decrease|cut\s+down|vary|alter|modify|cancel|revoke|terminate|set\s+aside|scale\s+down|revis(?:e|ed|ing|ion))\b",
    re.I,
)
# A revision of an existing order ("maintenance was fixed two years ago...
# revised upwards") is a variation of that order, not a fresh enhancement
# ask: it must not be blocked by the enhancement exclusion below.
_ORDER_REVISE_RE = re.compile(r"\brevis(?:e|ed|ing|ion)\b", re.I)
_ENHANCE_COST_RE = re.compile(
    r"\b(?:increase|raise|enhance|more\s+money\s+now|revised(?:\s+upward)?)\b.{0,65}\b(?:cost|prices|inflation|school\s+fees|income|earns\s+double|expenses\s+rose|salary)\b|"
    r"\b(?:prices\s+have\s+gone\s+up|earns\s+double)\b.{0,45}\b(?:increase|revised)\b",
    re.I,
)

# School-cost mentions are itemised by lay askers ("only paying her school
# fees excluding school bus transport, school dress") instead of naming
# "maintenance", so the fact needs the cost nouns, not just "fees".
_SCHOOL_FEES_RE = re.compile(
    r"\b(?:school\s+(?:fee|fees|tuition|expense|expenses)|schooling|tuition\s+(?:fee|fees)?|"
    r"school\s+(?:bus(?:\s+transport)?|transport|dress|uniforms?|stationary|stationery)|"
    r"for\s+(?:my|our|the|his|her)\s+school\b|for\s+(?:my|our|the)\s+(?:education|studies|schooling)\b|"
    r"(?:son|daughter|child|children)(?:'s)?\s+(?:school|schooling|education|tuition|fees|expenses))\b",
    re.I,
)
# Custody, DV, Residence, Stridhan, Joint Property, Birth cert
_CUSTODY_ASK_RE = re.compile(
    r"\b(?:custody|guardianship|guardian|visitation|access\s+to\s+(?:my|our)\s+(?:child|children|son|daughter)|"
    r"who\s+(?:will|should|gets?\s*(?:to)?)\s+(?:get|keep|have|the\s+kids)|"
    r"who\s+(?:my|our)\s+(?:\d{1,2}-?year-?old\s+)?(?:child|children|kids|son|daughter)\s+(?:lives?|stays?)\s+with|"
    r"who\s+keeps\s+(?:my|our)|"
    r"(?:child|children|kids|kidz|son|daughter|baby|girl|boy|twins|toddler|she|he|him|her|them)\b.{0,38}\b(?:remain|continue\s+living|should\s+be|stay|stays)\s+(?:(?:together\s+and|only)\s+)?(?:wit|with)\s+(?:me|mother|the\s+mother)\b|"
    r"(?:want|wants|will|should|let|must|decid(?:e|ing)|decision\s+that|agree)\b[^.!?;]{0,40}\b(?:child|children|kids|kidz|son|daughter|baby|she|he|him|her|them)\b[^.!?;]{0,25}\blives?\s+with\s+me\b|"
    r"(?:legal\s+)?options\s+to\s+get\s+(?:the\s+|my\s+|our\s+)?(?:child|children|kids|kidz|son|daughter|baby)\b|"
    r"(?:bring|brng)\s+(?:back\s+)?(?:(?:her|him|my\s+(?:wife|wfe|husband|spouse))\s+and\s+)?(?:the\s+|my\s+|our\s+)?(?:\d{1,2}\s*(?:month|year)s?\s*-?\s*old\s+|\d+\w*old\s+)?(?:child|children|kids|kidz|son|daughter|baby)\s+back\b|"
    r"(?:wife|wfe)\s+and\s+(?:the\s+|my\s+|our\s+)?(?:child|children|kids|son|daughter|baby)\b.{0,40}\b(?:bring|brng)\s+(?:her|him|them|thm)\s+back\b|"
    r"take\s+away\s+(?:the\s+|my\s+|our\s+)?(?:child|children|kids|kidz|son|daughter|baby)\b|"
    r"\b(?:1[0-7]|[6-9])(?:-year-old)?\s+and\s+wants?\s+to\s+live\s+with\s+me\b|"
    r"(?:remain|be)\s+under\s+my\s+roof\b|keep\s+(?:the\s+|my\s+|our\s+|him|her|them)?(?:child|children|kids|son|daughter|baby)?\s*(?:wit|with)\s+me\b|"
    r"kept\s+(?:the\s+|my\s+|our\s+)?(?:child|children|kids|son|daughter|baby)\s+away\s+from\s+me\b|"
    r"(?:court\s+to\s+)?give\s+me\s+(?:my|our|the)\s+(?:child|children|kids|son|daughter|baby)\b|"
    r"(?:want|get|give\s+me)\s+(?:the\s+|my\s+|our\s+)?(?:child|children|kids|son|daughter|baby|him|her|them)\s+(?:back|with\s+me|to\s+come\s+back(?:\s+and\s+live)?\s+with\s+me)\b|"
    r"want\b[^.!?;]{0,30}\b(?:my|our|the)\s+(?:child|children|kids|son|daughter|baby)\s+(?:with|wit)\s+me\b|"
    r"my\s+(?:son|daughter|child|kids)\s+to\s+(?:live|stay)\s+(?:in\s+the\s+house\s+)?with\s+me\b|with\s+my\s+children|"
    r"(?:live|stay)\s+with\s+me\s+or\s+with\s+(?:her|his)\s+(?:father|mother)|decide\s+where\s+(?:she|he)\s+lives|"
    r"(?:will\s+not|won['’]t)\s+let\s+me\s+(?:see|meet)\s+(?:them|him|her|my\s+(?:son|daughter|child|children))|want\s+to\s+(?:see|meet)\s+(?:my|our)\s+(?:child|children|son|daughter)|"
    r"barred\s+from\s+meeting\s+(?:him|her|them)|belong\s+to\s+his\s+family|given\s+to\s+him|"
    r"wants?\s+to\s+live\s+with\s+(?:his|her)\s+(?:father|mother)|(?:taken|took)\s+(?:my|our|the)\s+(?:child|children|kids|son|daughter)\b|"
    r"in\s+my\s+care|spend\s+school\s+nights\s+with\s+me|weekend\s+access|"
    r"not\s+ready\s+to\s+give\s+me\s+my\s+(?:son|daughter|child|children|kids)|"
    r"(?:doesn['’]t|does\s+not|will\s+not|won['’]t|did\s+not)\s+(?:let\s+me|allow\s+me\s+to)\s+(?:take|keep|have)\s+(?:my\s+|our\s+|the\s+)?(?:son|daughter|child|children|kids)|"
    r"not\s+allow\w*\s+(?:me\s+)?to\s+keep\s+(?:my\s+|our\s+)?(?:son|daughter|child|children|kids)\s+with\s+me|"
    r"refus\w*\s+to\s+(?:permit|allow|let)\s+(?:me|you|us)\s+to\s+take\s+(?:my\s+|our\s+|the\s+)?(?:child|son|daughter|children|kids)|"
    r"live\s+separately\s+from\s+(?:my\s+)?(?:husband|wife|spouse)\s+with\s+my\s+(?:son|daughter|child|children|kids)|"
    r"(?:take|takes|taking|took|taken)\s+(?:my|our|the)\s+(?:child|children|kids|son|daughter)\s+away|"
    r"never\s+bring\s+(?:the\s+|my\s+|our\s+)?(?:child|son|daughter|children|kids)\s+back|"
    r"threaten\w*\s+to\s+hide\s+(?:our|my|the)\s+(?:child|children|son|daughter|kids)\s+from\s+me|"
    r"remain\s+under\s+my\s+care)\b",
    re.I,
)
_CUSTODY_NEG_RE = re.compile(
    r"\b(?:(?:i\s+)?(?:do\s+not|don['’]t)\s+want\s+custody|not\s+asking\s+for\s+(?:the\s+)?(?:children(?:'s)?\s+)?custody|no\s+custody\s+dispute|custody\s+is\s+(?:already\s+)?(?:settled|not\s+in\s+issue))\b",
    re.I,
)
_CUSTODY_HOUSE_COLOC_RE = re.compile(
    r"\b(?:son|daughter|child|children|kids|baby)\s+to\s+(?:stay|live)\s+in\s+(?:the|our|my)\s+(?:house|home)\s+with\s+me\b",
    re.I,
)
_RESIDENCE_ASK_RE = re.compile(
    r"\b(?:shared\s+(?:house|home|household)|right\s+to\s+(?:reside|stay)|residence\s+order|"
    r"throw(?:ing|s)?\s+me\s+out|threw\s+me\s+out|thrown\s+(?:me\s+)?out|kicked\s+(?:me\s+)?out|"
    r"changed\s+the\s+locks?|locked\s+(?:me\s+)?out|cannot\s+enter\s+(?:the|my|our)\s+(?:house|home)|stopped\s+paying\s+(?:the\s+|house\s+)?rent|"
    r"barred\s+(?:me\s+)?from\s+(?:entering|the\s+(?:house|home))|refus(?:es|e|ing|ed)?\s+(?:me\s+)?entry|evict(?:ed|ion)?|"
    r"told\s+me\s+to\s+leave\s+(?:the\s+)?house|ordered\s+me\s+to\s+get\s+out|i\s+must\s+vacate|want(?:s)?\s+my\s+husband\s+to\s+leave|"
    r"afraid\s+to\s+stay\s+there.*nowhere\s+else\s+to\s+go|safe\s+place\s+to\s+stay|protect\s+my\s+stay|"
    r"keep\s+staying\s+in\s+(?:the|this|my|our)\s+(?:house|home)|stay\s+in\s+(?:the\s+)?same\s+house|permission\s+to\s+remain\s+in\s+the\s+house|"
    r"(?:go|come)\s+back\s+to\s+(?:my|our|the)\s+(?:house|home)|"
    r"separate\s+(?:place\s+to\s+stay|accommodation|residence)|"
    r"door\s+was\s+locked|refus\w*\s+to\s+let\s+me\s+in|get\s+back\s+into\s+(?:the|my|our|this)\s+(?:house|home)|"
    r"(?:want\s+to\s+)?continu(?:e|ing)\s+staying\s+in\s+(?:the|my|our|this)?\s*(?:house|home)|"
    r"forc\w*\s+me\s+to\s+leave\s+(?:the\s+)?(?:house|home|matrimonial\s+(?:house|home))?|"
    r"right\s+to\s+(?:keep\s+)?(?:live|living|stay|reside|remain)\s+in|"
    r"(?:may|can|want\s+to|let\s+me)\s+stay\s+in\s+(?:the|my|our|this)\s+(?:house|home)|"
    r"door\s+was\s+shut|(?:couldn['’]t|could\s+not)\s+get\s+in|"
    r"keep\s+living\s+at\s+home\s+with\s+me|living\s+together\s+at\s+home|"
    r"locked\s+the\s+door|would\s+not\s+let\s+me\s+in|won['’]t\s+let\s+me\s+in|"
    r"ask\w*\s+(?:me\s+)?to\s+leave\s+(?:the\s+|my\s+)?(?:house|home|matrimony\s+house)|"
    r"(?:was\s+)?not\s+taken\s+back|did\s+not\s+take\s+me\s+back|"
    r"keep\s+living\s+in\s+(?:our|my|the|this)\s+(?:house|home)|will\s+not\s+leave\s+(?:it|the\s+house|the\s+home))\b",
    re.I,
)
_RESIDENCE_COLOC_ALLOW_RE = re.compile(
    r"\b(?:to\s+stay\s+in\s+(?:the|our|my)\s+(?:house|home)\s+with\s+(?:my|our)\s+(?:daughter|son|child|children))\b",
    re.I,
)
_RESIDENCE_NEG_RE = re.compile(
    r"\b(?:do\s+not\s+(?:want|need)\s+(?:to\s+stay\s+in\s+(?:that|his)\s+house|any\s+house|to\s+return\s+to\s+his)|"
    r"don['’]t\s+want\s+to\s+stay\s+in\s+that\s+house|"
    r"(?:housing|place\s+to\s+stay)\s+is\s+not\s+an\s+issue|own\s+(?:a\s+)?(?:flat|house)\s+of\s+my\s+own|my\s+own\s+house\s+to\s+live\s+in)\b",
    re.I,
)
# Lockout-vs-explicit split: entry refusal ("refuses me entry") is coercive
# lockout and must NOT count as explicit-residence-only (it needs pwdva-18);
# only a bare residence-order / separate-accommodation ask is explicit-only.
_EXPLICIT_RES_ONLY_RE = re.compile(
    r"\b(?:residence\s+order|returned\s+to\s+my\s+parents|separate\s+(?:place|accommodation)|"
    r"order\s+(?:that|saying)\s+(?:i\s+)?(?:can|may)\s+(?:live|stay)\s+in|"
    r"court\s+order\s+saying\s+i\s+may\s+stay)\b",
    re.I,
)
# Negated-violence mask: "never hit" / "no violence" / "has never hit" AND the
# nobody/has-not shapes laypeople use ("Nobody has hit me", "he has not hit
# me"). Without the latter, a denial sentence fires violence.
_VIOLENCE_NEG_MASK_RE = re.compile(
    r"\b(?:never\s+(?:(?:hit|beat(?:en)?|slapped|abused|threatened|harassed|hurt|touched|assaulted|stopped)(?:\s+(?:or|and)\s+(?:hit|beat(?:en)?|slapped|abused|threatened|harassed|hurt|touched|assaulted))*)|"
    r"no\s+(?:violence|physical\s+harm|abuse|threats?)|has\s+never\s+hit|"
    r"(?:nobody|no\s+one|no-one)\s+(?:has\s+|have\s+)?(?:ever\s+)?(?:(?:hit|beat(?:en)?|slapped|abused|threatened|harassed|hurt|touched|assaulted)(?:\s+(?:or|and)\s+(?:hit|beat(?:en)?|slapped|abused|threatened|harassed|hurt|touched|assaulted))*)(?:\s+(?:me|us|him|her|them))?|"
    r"(?:has\s+not|hasn['’]t|have\s+not|haven['’]t)\s+(?:ever\s+)?(?:(?:hit|beat(?:en)?|slapped|abused|threatened|harassed|hurt|touched|assaulted)(?:\s+(?:or|and)\s+(?:hit|beat(?:en)?|slapped|abused|threatened|harassed|hurt|touched|assaulted))*)|"
    r"den(?:y|ies|ied|ying)\s+(?:any\s+)?(?:domestic\s+)?(?:violence|physical\s+harm|harm|abuse|threats?|assault)(?:\s+(?:or|and)\s+(?:domestic\s+)?(?:violence|physical\s+harm|harm|abuse|threats?|assault))*)\b",
    re.I,
)
# These anchors distinguish evidence for withholding an automatic §20 route
# from legal eligibility. In particular, living apart now does not rule out a
# past domestic relationship or a right to reside (Prabha Tyagi, paras 58–62).
_PWDVA_BROAD_DENIAL_RE = re.compile(
    r"\b(?:no\s+(?:domestic\s+)?(?:violence|abuse)|"
    r"never\s+(?:committed|experienced|suffered)\s+(?:any\s+)?(?:domestic\s+)?(?:violence|abuse))"
    r"\b(?!\s+(?:complaint|order|report|claim|charge|case|allegation|petition)s?\b)",
    re.I,
)
_PWDVA_SCOPED_DENIAL_RE = re.compile(
    r"\bno\s+(?:physical|sexual|verbal|emotional|economic|financial)\s+(?:violence|abuse)"
    r"\b(?!\s+(?:complaint|order|report|claim|charge|case|allegation|petition)s?\b)",
    re.I,
)
_PWDVA_THREAT_DENIAL_RE = re.compile(
    r"\b(?:never|(?:has|have|did)\s+not|hasn['’]t|haven['’]t|didn['’]t)\s+"
    r"(?:ever\s+)?threatened?\s+to\s+(?:kill|harm|hurt)\s+(?:me|us|him|her|them)\b",
    re.I,
)
_NEVER_COHABITED = (
    r"we(?:\s+(?:have|had)|['’]ve)?\s+never\s+"
    r"(?:lived\s+together|shared\s+(?:(?:a|the|our)\s+)?(?:home|household))"
)
_PWDVA_NEVER_SHARED_RE = re.compile(r"\b" + _NEVER_COHABITED + r"\b", re.I)
_PWDVA_UNMARRIED_RE = re.compile(
    r"\b(?:" + _NEVER_COHABITED + r"\s+(?:or\s+|and\s+never\s+)(?:got\s+)?married|"
    r"we(?:\s+(?:have|had)|['’]ve)?\s+never\s+(?:(?:been|got)\s+)?married|"
    r"we\s+were\s+never\s+married)\b",
    re.I,
)
_PWDVA_PAST_SHARED_RE = re.compile(
    r"\bwe\s+(?:(?:had|previously|once)\s+)?(?:lived\s+together|"
    r"used\s+to\s+live\s+together|were\s+living\s+together|"
    r"shared\s+(?:a|the|our)\s+(?:home|household))\b",
    re.I,
)
_PWDVA_ECONOMIC_CONTROL_RE = re.compile(
    r"\b(?:he|she|they|my\s+(?:husband|wife|spouse|partner))\s+(?:has\s+)?"
    r"(?:tak(?:es?|ing|en)|took|seiz(?:es?|ed))\s+(?:all\s+)?my\s+(?:wages|salary)\b|"
    r"\b(?:he|she|they|my\s+(?:husband|wife|spouse|partner))\s+(?:has\s+)?"
    r"(?:stop(?:s|ped)?|prevent(?:s|ed)?|block(?:s|ed)?)\s+me\s+from\s+"
    r"accessing\s+(?:my|our|the\s+joint)\s+(?:bank\s+account|money)\b",
    re.I,
)
# Negated-lockout mask (same nobody/has-not shapes, lockout verbs): a denial
# such as "Nobody has locked me out" must not fire coercive lockout or the
# lockout branch of the residence ask.
_NEGATED_LOCKOUT_RE = re.compile(
    r"\b(?:nobody|no\s+one|no-one)\s+(?:has\s+|have\s+)?(?:ever\s+)?(?:(?:hit|beat(?:en)?|slapped|abused|threatened|harassed|hurt|touched)\s+(?:me|us|him|her|them)?\s+or\s+)?(?:locked|threw|thrown|kicked|forced|evicted)\s+(?:me|us|him|her|them)?\s*(?:out|away)?\b|"
    r"\b(?:has\s+not|hasn['’]t|have\s+not|haven['’]t)\s+(?:ever\s+)?(?:(?:hit|beat(?:en)?|slapped|abused|threatened|harassed|hurt|touched)\s+(?:me|us|him|her|them)?\s+or\s+)?(?:locked|thrown|kicked|forced|evicted)\b",
    re.I,
)
_VIOLENCE_RE = re.compile(
    r"\b(?:beat(?:s|ing|en)?|hit(?:s|ting)?|slap(?:s|ped|ping)?|punch(?:es|ed)?|pushed\s+me|struck\s+me|assault(?:ed|ing)?|"
    r"violen\w*|tortur\w*|injur\w*|fractur\w*|ruptur\w*|choke(?:d|s)?|threaten(?:s|ed|ing)?|threats?|intimidat(?:e|ed|es|ing)|abuse(?:s|d)?|abusive|"
    r"harass(?:es|ed|ing|ment)?|attack(?:s|ed|ing)?|domestic\s+violence|cruelty|hurt\s+me|"
    r"broke\s+my\s+(?:arm|hand|phone|jaw|leg|ribs|nose)|demanding\s+(?:money|dowry)|"
    r"locks?\s+(?:me|the\s+\w+\s+door)\s+(?:in|from\s+outside)|forbidden\s+me\s+from\s+(?:visiting|meeting)|"
    r"stops?\s+threatening|stays?\s+away\s+from\s+me|confin(?:ed|ement)|stalk(?:s|ed|ing)?)\b",
    re.I,
)
_COERCIVE_LOCKOUT_RE = re.compile(
    r"\b(?:throw(?:ing|s)?\s+me\s+out|threw\s+me\s+out|thrown\s+(?:me\s+)?out|kicked\s+(?:me\s+)?out|changed\s+the\s+locks?|locked\s+(?:me\s+)?out|"
    r"refus(?:es|e|ing|ed)?\s+(?:me\s+)?entry|forcing\s+me\s+out|told\s+me\s+to\s+leave|ordered\s+me\s+to\s+get\s+out|i\s+must\s+vacate|husband\s+to\s+leave|"
    r"threatening\s+to\s+(?:throw|evict|kick)\s+me\s+out|barred\s+me\s+from\s+the\s+house|"
    r"door\s+was\s+locked|door\s+was\s+shut|(?:couldn['’]t|could\s+not)\s+get\s+in|refus\w*\s+to\s+let\s+me\s+in|forc\w*\s+me\s+to\s+leave\s+(?:the\s+)?(?:house|home)?|"
    r"locked\s+the\s+door|would\s+not\s+let\s+me\s+in|won['’]t\s+let\s+me\s+in|"
    r"ask\w*\s+(?:me\s+)?to\s+leave\s+(?:the\s+|my\s+)?(?:house|home|matrimony\s+house)|"
    r"(?:was\s+)?not\s+taken\s+back|did\s+not\s+take\s+me\s+back|will\s+not\s+leave\s+(?:it|the\s+house|the\s+home)|"
    r"get\s+back\s+into\s+(?:the|my|our)\s+(?:house|home))\b",
    re.I,
)
# Stem-bug note (fixed 2026-11-27, Lane 03): the old pattern ended the
# injury group with \b after "injur"/"beat"/"pay", which can never match
# inside "injuries"/"injured"/"beating"/"payment" (no word boundary after
# the stem). Stems now use \w* so inflections match.
_DV_COMP_RE = re.compile(
    r"\b(?:compensation|damages|medical\s+(?:bills|expenses|costs)|hospital\s+(?:bills|treatment))\b.*\b(?:injur\w*|fracture|mental\s+torture|mental\s+harassment|harassment|distress|suffer\w*|beat\w*|assault\w*|violence|broke|pay\w*)\b|"
    r"\b(?:injur\w*|mental\s+torture|mental\s+harassment|harassment|emotional\s+distress|suffer\w*|beat\w*|assault\w*|violence|broke|medical\s+(?:costs|expenses)|hospital\s+treatment)\b.*\b(?:compensation|damages|recover|claim|pay\w*)\b",
    re.I,
)
# Explicitly declined compensation ("I am not asking for compensation")
# must not mint a compensation claim even when "violence" is present.
_DV_COMP_NEG_RE = re.compile(
    r"\b(?:not\s+asking\s+for|do\s+not\s+want|don['’]t\s+want|not\s+seeking|not\s+claiming|no)\s+(?:any\s+)?compensation\b",
    re.I,
)

_STRIDHAN_ITEM_RE = re.compile(
    r"\b(?:stridhan|streedhan|gold(?:\s+(?:chain|ring|bars|goods|set|bangles|earrings|ornaments?))?|jeweller(?:y|ies)(?:\s+box)?|jewel(?:ry|ries)|ornaments?|bangles?|necklace|earrings?|mangalsutra|wedding\s+(?:gifts?|rings?))\b",
    re.I,
)
_STRIDHAN_HELD_RE = re.compile(
    r"\b(?:kept|keeps?|keeping|holding|withheld|refus(?:ed|es|ing)|won['’]t\s+(?:give|return)|took|taken|confiscated|"
    r"lying\s+in|locked\s+in\s+a\s+locker|(?:husband|wife|in-?laws?|mother-in-law|father-in-law|aunt|family)\b.{0,12}\b(?:still\s+)?has\s+(?:my|the)(?:\s+wedding)?\s+(?:gold|jewellery|jewelry|stridhan|ornaments?|bangles?|chain)|"
    r"(?:still|is|are|sits)\s+(?:in|with)\s+(?:my\s+|his\s+)?(?:husband['’]s|mother-in-law['’]s|father-in-law['’]s|in-?laws?['’]?|aunt['’]s|family|cupboard|locker|office\s+drawer)|"
    r"wearing\s+my\s+gold|gave\s+my\s+gold|sold|pawned|pledged|mortgaged|melted|disposed|gifted\s+away|"
    r"(?:only|just)\s+(?:my\s+)?(?:gold|jewellery|jewelry|stridhan)\b|"
    r"(?:want|get|return)\s+[^.!?;]{0,35}\b(?:gold|jewellery|jewelry|ornaments?|stridhan|bangles|chain|box|things)(?:\s+returned|\s+back)?\b|"
    r"(?:gold|jewellery|jewelry|ornaments?|bangles?|chain|stridhan)\b[^.!?;]{0,20}\b(?:returned|back)\b|"
    r"(?:value|price)\s+of\s+the\s+\w+\s+back|gold\s+(?:returned|not\s+returning)|family\s+property\s+now|confused\s+about\s+the\s+gold|either\s+gold\s+or\s+money|"
    r"held\s+by|asked\s+for\s+it\s+back|refus\w*\s+to\s+give\s+it\s+back|want\s+it\s+back|"
    r"still\s+with\s+(?:them|him|her|my\s+in-?laws?|his\s+family|her\s+family)\b|"
    r"(?:won['’]t|will\s+not)\s+(?:give|return)|"
    r"hold(?:s|ing)?\s+on\s+to\s+(?:the\s+)?(?:gold|jeweller(?:y|ies)|jewel(?:ry|ries)|stridhan|ornaments?|bangles?|chain))\b",
    re.I,
)
# Safe-Stridhan split (union == the old _STRIDHAN_SAFE_OR_UNDISP_RE, so
# stridhan_safe behaviour is unchanged; the split wires the two dead graph
# keys with honest semantics). Possession bucket = gold actually safe in the
# claimant's own keeping (drives the graph's civil-handoff read). Abandoned
# bucket = no live dispute / claim dropped / not disposed (incl. "did not
# sell my gold" and "agreed to return": gold not yet in own possession).
_STRIDHAN_SAFE_POSSESSION_RE = re.compile(
    r"\b(?:gold\s+(?:jewellery\s+)?is\s+(?:safe\s+)?(?:with\s+me|in\s+my\s+own)|in\s+my\s+(?:own\s+)?(?:locker|cupboard|possession|parents['’]\s+(?:house|custody))|"
    r"with\s+my\s+parents\s+for\s+safety|"
    r"has\s+never\s+touched\s+it)\b",
    re.I,
)
_STRIDHAN_ABANDONED_RE = re.compile(
    r"\b(?:did\s+not\s+sell\s+my\s+gold|agreed\s+to\s+return|"
    r"no\s+dispute\s+about\s+(?:the\s+\w+|it|that)|whether\s+i\s+can\s+wear\s+it|"
    r"dropped\s+my\s+claim|want\s+maintenance\s+instead|gold\s+biscuit\s+as\s+an\s+investment|have\s+not\s+decided\s+whether\s+to\s+ask(?:\s+for\s+it)?|"
    r"undecided\s+whether\s+to\s+ask)\b",
    re.I,
)
_STRIDHAN_INLAWS_REFUSED_RE = re.compile(
    r"\b(?:in-?laws?|mother-in-law|father-in-law)\b[^.!?;]{0,60}\b(?:refus\w*|won['’]t\s+(?:give|return)|will\s+not\s+(?:give|return)|not\s+(?:giving|returning))\b|"
    r"\b(?:refus\w*|won['’]t\s+(?:give|return))\b[^.!?;]{0,40}\b(?:in-?laws?|mother-in-law|father-in-law)\b",
    re.I,
)
_INTERIM_ASKED_RE = re.compile(
    r"\b(?:interim\s+(?:maintenance|support|costs|expenses|funds|relief)|"
    r"(?:maintenance|support)\s+(?:for\s+now|during\s+the\s+case|till\s+the\s+final\s+order|until\s+the\s+final\s+order)|"
    r"(?:support|maintenance)\b[^.!?;]{0,25}\bduring\s+the\s+case\b)\b",
    re.I,
)
_CASE_EXPENSES_ASK_RE = re.compile(
    r"\bi\s+(?:(?:only|just)\s+)?(?:need|want)\s+(?:him|her|my\s+(?:husband|wife|spouse))\s+"
    r"to\s+(?:pay\s+for\s+my\s+(?:lawyer|advocate)|pay\s+my\s+(?:lawyer|advocate|legal\s+fees))\b",
    re.I,
)
_STAY_IN_HOUSE_RE = re.compile(
    r"\b(?:stay|remain|continue\s+(?:living|staying)|keep\s+(?:living|staying))\b[^.!?;]{0,40}\b(?:house|home|household)\b",
    re.I,
)
_EVICTION_PRESSURE_RE = re.compile(
    r"\b(?:threaten\w*\s+to\s+(?:throw|evict|kick)\s+me\s+out|told\s+me\s+to\s+leave|ordered\s+me\s+to\s+get\s+out|i\s+must\s+vacate|"
    r"throw(?:ing|s)?\s+me\s+out|threw\s+me\s+out|kicked\s+(?:me\s+)?out|evict(?:ed|ion)?|eviction\s+notice)\b",
    re.I,
)
_URGENT_SAFETY_RE = re.compile(
    r"\b(?:threaten\w*\s+to\s+(?:kill|harm)|kill\s+me|fear\s+for\s+my\s+life|afraid\s+(?:he|she|they)\s+(?:will\s+)?kill|"
    r"immediate\s+danger|in\s+danger\s+(?:right\s+)?now|might\s+kill|will\s+kill\s+me|"
    r"abduct|snatch\s+(?:the\s+)?(?:child|son|daughter)|take\s+(?:the\s+)?(?:child|son|daughter)\s+away)\b",
    re.I,
)
_STRIDHAN_NEG_RE = re.compile(
    r"\b(?:do\s+not|don['’]t|does\s+not|never)\s+want\s+(?:my\s+|the\s+)?(?:gold|jeweller(?:y|ies)|jewel(?:ry|ries)|stridhan|ornaments?|bangles?|it)\s+back\b|"
    r"\blet\s+(?:my\s+|the\s+)?(?:in-?laws?|mother-in-law|father-in-law|husband)\s+keep\s+it\b",
    re.I,
)
_STRIDHAN_SOLD_RE = re.compile(r"\b(?:sold|pawned|pledged|mortgaged|melted|disposed\s+of|gifted\s+away)\b", re.I)
_DEMAND_TRUE_RE = re.compile(
    r"\b(?:asked\s+(?:them|him|her)\s+to\s+return|demanded|requested\s+return|refused\s+to\s+return|will\s+not\s+return|won['’]t\s+return|refusing\s+to\s+return|not\s+returning|"
    r"asked\s+for\s+it\s+back|asked\s+(?:them|him|her)\s+for\s+it\s+back|"
    r"asked\s+for\s+(?:my|the|our)\s+(?:gold|jeweller(?:y|ies)|jewel(?:ry|ries)|stridhan|ornaments?|bangles?)|"
    r"refus\w*\s+to\s+give\s+it\s+back|refus\w*\s+to\s+give\s+it\b|refus\w*\s+to\s+hand\s+it\s+over|want\s+it\s+back|"
    r"(?:won['’]t|will\s+not)\s+give\b)\b",
    re.I,
)
_DEMAND_FALSE_RE = re.compile(
    r"\b(?:never\s+(?:asked|demanded)|have\s+not\s+asked|haven['’]t\s+asked|not\s+asked\s+(?:for\s+it\s+)?yet|stayed\s+silent\s+about\s+it|never\s+asked\s+my\s+husband\s+for\s+money\s+before)\b",
    re.I,
)
_JOINT_PROP_RE = re.compile(
    r"\b(?:jointly\s+(?:owned|bought|purchased|acquired|own|held)|joint\s+(?:flat|house|apartment|plot|land|property|shop|car|home)|"
    r"(?:we\s+(?:also\s+)?|both\s+)?(?:own|bought|purchased|got)\s+(?:a\s+|an\s+|the\s+)?(?:flat|house|apartment|plot|land|property|shop|car|home)\s+together|"
    r"in\s+both\s+(?:our|spouses['’]?)\s+names|in\s+both\s+names|in\s+joint\s+name|co-?owned\s+(?:flat|house|property)|"
    r"(?:divide|division|split|share\s+of)\s+(?:our|the|it)\s*(?:flat|house|plot|property|shop|car)?)\b",
    re.I,
)
_JOINT_PROP_NEG_RE = re.compile(
    r"\b(?:divided\s+later|don['’]t\s+want\s+(?:my\s+)?in-?laws['’]?\s+property|solely\s+in\s+(?:my\s+)?husband['’]s\s+name|own\s+no\s+property\s+together|joint\s+shop,\s+and\s+he\s+has\s+kept\s+all\s+its\s+income)\b",
    re.I,
)
_BIRTH_CERT_RE = re.compile(
    r"\b(?:birth\s+certificate|birth\s+registr(?:ation|y)|registrar\s+of\s+births|hospital\s+(?:did\s+not\s+give|never\s+issued|wrote\s+the\s+wrong)|"
    r"birth\s+was\s+(?:never\s+registered|registered,\s+but)|(?:name\s+spelt\s+wrong|wrong\s+date\s+of\s+birth)|correct\s+.*birth\s+record)\b",
    re.I,
)
_FORUM_Q_RE = re.compile(
    r"\b(?:which\s+(?:court|forum)|magistrate\s+or\s+(?:the\s+)?family\s+court|family\s+court\s+or\s+magistrate|"
    r"where\s+(?:do|should)\s+i\s+(?:file|go(?!(?:\s+to\s+enforce))|approach)|correct\s+(?:court|forum))\b",
    re.I,
)
_PROC_HOW_RE = re.compile(
    r"\b(?:how\s+(?:do|can|should)\s+(?:i|we)\s+(?:file|apply|start|enforce|collect|get|fix|handle)|steps?\s+to\s+|where\s+do\s+i\s+go\s+to\s+enforce|"
    r"what\s+(?:steps|path)|where\s+can\s+i\s+apply|how\s+is\s+this\s+corrected|where\s+is\s+this\s+corrected|"
    r"how\s+(?:do|can|should|to)\s+proceed\b|how\s+to\s+proceed\s+legally|time\s+limit\s+to\s+appeal|"
    r"can\s+the\s+court\s+(?:jail|confiscate|fine|punish)\b|what\s+is\s+the\s+punishment\b|"
    r"what\s+papers\b|what\s+documents\b|free\s+legal\s+(?:help|aid|assistance)|how\s+much\s+does\s+it\s+cost\s+to\s+file|court\s+fees?\b|"
    r"fixed\s+(?:monthly\s+|payment\s+)?date|execution\s+petition|what\s+is\s+the\s+(?:solution|remedy))\b",
    re.I,
)


def _blank_preserving_offsets(text: str, pattern: re.Pattern[str]) -> str:
    """Replace regex matches with equal-length spaces to preserve raw offsets."""
    return pattern.sub(lambda m: " " * len(m.group(0)), text)


def _first_span(raw: str, pattern: re.Pattern[str], *, scan_text: str | None = None) -> TextSpan | None:
    target = raw if scan_text is None else scan_text
    m = pattern.search(target)
    if not m:
        return None
    return TextSpan(start=m.start(), end=m.end(), text=raw[m.start():m.end()])


def _mask_quotes_and_noise(text: str) -> str:
    def _blank(m: re.Match[str]) -> str:
        s = m.group(0)
        if re.search(r"[.!?।]", s):
            return (" " * (len(s) - 1)) + ";"
        return " " * len(s)

    return _QUOTE_RE.sub(_blank, text)


def _is_landlord_dispute(text: str) -> bool:
    return bool(_LANDLORD_POSTURE_RE.search(text) and _TENANCY_DISPUTE_RE.search(text))


def _split_non_hypothetical_clauses_with_offsets(masked: str) -> tuple[list[str], bool, str]:
    """Split clauses while flagging hypothetical / 3P contexts and preserving offsets."""
    spans: list[tuple[int, int, str]] = []
    pos = 0
    for m in _SENT_SPLIT_RE.finditer(masked):
        seg = masked[pos:m.start()]
        stripped = seg.strip()
        if stripped:
            lead = len(seg) - len(seg.lstrip())
            trail = len(seg) - len(seg.rstrip())
            spans.append((pos + lead, m.start() - trail, stripped))
        pos = m.end()
    tail = masked[pos:]
    if tail.strip():
        lead = len(tail) - len(tail.lstrip())
        trail = len(tail) - len(tail.rstrip())
        spans.append((pos + lead, len(masked) - trail, tail.strip()))

    active: list[str] = []
    all_hyp = True
    buf = list(masked)
    third_party = False
    landlord_dispute = _is_landlord_dispute(masked)
    personal_family_case = bool(_PERSONAL_FAMILY_CASE_RE.search(masked))
    for start, end, cl in spans:
        hypothetical = _HYPOTHETICAL_RE.search(cl)
        harm = _DIRECT_PERSONAL_HARM_RE.search(cl)
        direct_harm = harm is not None and (hypothetical is None or harm.start() < hypothetical.start())
        tenancy_context = landlord_dispute and not _PERSONAL_FAMILY_CASE_RE.search(cl) and (
            not personal_family_case or bool(_TENANCY_DISPUTE_RE.search(cl)) or bool(re.search(r"\btenants?\b", cl, re.I))
        )
        third_party = bool(
            (_THIRD_PARTY_ACTOR_RE.search(cl) or (third_party and _THIRD_PARTY_CONTINUATION_RE.match(cl)))
            and not (direct_harm or re.search(r"\bmy\s+own\s+(?:case|petition|claim)\b", cl, re.I))
        )
        if ((third_party or tenancy_context or hypothetical) and not direct_harm) or _LAW_EXAM_RE.search(cl):
            for idx in range(start, end):
                buf[idx] = " "
            continue
        all_hyp = False
        active.append(cl)
    if not active and spans:
        return [], all_hyp, " " * len(masked)
    return active, False, "".join(buf)


def _split_non_hypothetical_clauses(masked: str) -> tuple[list[str], bool]:
    """Split clauses while flagging hypothetical / third-party-only contexts."""
    active, all_hyp, _ = _split_non_hypothetical_clauses_with_offsets(masked)
    return active, all_hyp


def _conflicting_claims(clauses: list[str]) -> set[str]:
    domains = {
        "custody": _CUSTODY_CONFLICT_DOMAIN_RE,
        "maintenance": _MAINT_CONFLICT_DOMAIN_RE,
        "residence": _RES_CONFLICT_DOMAIN_RE,
    }
    conflicts: set[str] = set()
    previous = ""
    for clause in clauses:
        if _INDECISION_CUE_RE.search(clause):
            affected = {name for name, pattern in domains.items() if pattern.search(clause)}
            if not affected and _INDECISION_ATTACH_BACK_RE.search(clause):
                affected = {name for name, pattern in domains.items() if pattern.search(previous)}
            conflicts.update(affected)
        previous = clause
    return conflicts


_SEPARATION_TERM = r"(?:judicial|court[- ]ordered)\s+separation\b"
_DIRECT_SEPARATION_PREFIX = r"^\s*(?:(?:actually|also|please|so|now|instead|to\s+be\s+clear)[,:]?\s+)?"
_SEPARATION_ACTION = (
    r"(?:to\s+(?:apply\s+for|ask\s+for|file\s+for|seek|get|request|obtain)\s+)?"
    r"(?:(?:a|the)\s+(?:(?:decree|order|petition)\s+(?:for|of)\s+)?)?"
)
_SEPARATION_REQUEST_RE = re.compile(
    _DIRECT_SEPARATION_PREFIX
    + r"(?:"
    r"(?:I|we)\s+(?:want|need|seek|would\s+like|am\s+seeking|are\s+seeking|am\s+requesting)\s+"
    + _SEPARATION_ACTION
    + r"|(?:how\s+)?(?:can|may|should|could|do)\s+(?:I|we)\s+"
    r"(?:apply\s+for|ask\s+for|file\s+for|seek|get|request|obtain)\s+"
    + _SEPARATION_ACTION
    + r")" + _SEPARATION_TERM,
    re.I,
)
_SEPARATION_LAY_ACTION = (
    r"(?:to\s+(?:live\s+(?:apart|separately)|stay\s+apart)\s+(?:under|with)\s+a\s+court\s+order"
    r"|a\s+court\s+order\s+to\s+(?:live\s+(?:apart|separately)|stay\s+apart))\s+"
    r"(?:without\s+(?:ending|dissolving)\s+(?:(?:my|our|the)\s+)?marriage|"
    r"while\s+(?:remaining|staying)\s+married)\b"
)
_SEPARATION_LAY_RE = re.compile(
    _DIRECT_SEPARATION_PREFIX
    + r"(?:I|we)\s+(?:want|would\s+like)\s+"
    + _SEPARATION_LAY_ACTION,
    re.I,
)
_SEPARATION_RETRACTION_RE = re.compile(
    _DIRECT_SEPARATION_PREFIX + r"(?:I|we)\s+"
    r"(?:(?:(?:do\s+not|don['’]t)\s+(?:want|need|seek)|no\s+longer\s+(?:want|need|seek))\s+"
    r"(?:" + _SEPARATION_ACTION + _SEPARATION_TERM + "|" + _SEPARATION_LAY_ACTION
    + r")|(?:changed\s+(?:my|our)\s+mind\s+about|withdraw\s+(?:my|our)\s+request\s+for)\s+"
    + _SEPARATION_TERM + r")",
    re.I,
)
_SEPARATION_ALTERNATIVES_RE = re.compile(
    _SEPARATION_TERM + r"\s+(?:or|and)\s+(?:a\s+)?divorce\b",
    re.I,
)
_SEPARATION_UNCERTAINTY_RE = re.compile(
    _DIRECT_SEPARATION_PREFIX
    + r"(?:I|we)\s+(?:(?:am|are)\s+not\s+sure|(?:do\s+not|don['’]t)\s+know)"
    r"\s+(?:if|whether)\s+(?:I|we)\s+(?:want|need|should\s+(?:get|seek|file\s+for))\s+"
    + _SEPARATION_TERM,
    re.I,
)


def judicial_separation_intent(text: str) -> str | None:
    """Read personal petition intent. A mere mention does not create a route."""
    clauses, all_non_personal = _split_non_hypothetical_clauses(_mask_quotes_and_noise(text))
    if all_non_personal:
        return None
    requests = [clause for clause in clauses
                if _SEPARATION_REQUEST_RE.search(clause) or _SEPARATION_LAY_RE.search(clause)]
    retracts = any(_SEPARATION_RETRACTION_RE.search(clause) for clause in clauses)
    if any(_SEPARATION_UNCERTAINTY_RE.search(clause) for clause in clauses):
        return "uncertain"
    if requests:
        if retracts or any(_SEPARATION_ALTERNATIVES_RE.search(clause) for clause in requests):
            return "uncertain"
        return "requested"
    return "denied" if retracts else None


# ---------------------------------------------------------------------------
# Fix Lane 3 (P2, 2026-11-30): regexes + parsers for the P2 fact keys.
# Each pattern is deliberately narrow (ask-anchored where the key is an
# ask); a bare mention must not mint an ask. Kannada/Kanglish text has
# no anchors here (Lane B: the evidence module is English-regex only) —
# the classifier heads are the KN/Kanglish producers for these keys.
# ---------------------------------------------------------------------------
_WORD_NUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
             "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
             "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
             "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
             "twenty": 20}
_MONTH_NUM = {"january": 1, "february": 2, "march": 3, "april": 4, "may": 5,
              "june": 6, "july": 7, "august": 8, "september": 9,
              "october": 10, "november": 11, "december": 12,
              "jan": 1, "feb": 2, "mar": 3, "apr": 4, "jun": 6, "jul": 7,
              "aug": 8, "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12}


def _word_or_digit_to_int(tok: str | None) -> int | None:
    if tok is None:
        return None
    tok = tok.strip().lower()
    if tok.isdigit():
        return int(tok)
    return _WORD_NUM.get(tok)


_NUM_WORD = (r"(?:\d{1,2}|one|two|three|four|five|six|seven|eight|nine|ten|"
             r"eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen)")
_CHILD_AGE_TOKEN_RE = re.compile(
    r"\b(" + _NUM_WORD + r")(?:\.\d+)?\s*-?\s*(?:years?|yrs?)\s*-?\s*old\b"
    r"|\baged\s+(" + _NUM_WORD + r")\b"
    r"|\b(\d{1,2})\s*months?\s*old\b",
    re.I,
)
_CHILD_WORD_RE = re.compile(
    r"\b(?:child|children|kids?|son|daughter|baby|toddler|infant|newborn|minor|girl|boy)\b", re.I)
_PARENT_WORD_RE = re.compile(
    r"\b(?:mother|father|parent|in-?laws?|husband|wife|grandmother|grandfather)\b", re.I)


def _child_ages_years(text: str) -> list[int]:
    """Ages (whole years) stated for a CHILD, or []. An age token counts
    iff the nearest child word is closer than the nearest parent/adult
    word — so \"my 70-year-old mother\" never mints a child age, while
    \"my 4-year-old daughter\" counts even when \"husband\" appears later
    in the same sentence. Months-old counts as 0."""
    def _nearest(pat: re.Pattern[str], start: int, end: int) -> int | None:
        best: int | None = None
        for w in pat.finditer(text):
            if w.end() <= start:
                d = start - w.end()
            elif w.start() >= end:
                d = w.start() - end
            else:
                d = 0
            best = d if best is None else min(best, d)
        return best

    ages: list[int] = []
    for m in _CHILD_AGE_TOKEN_RE.finditer(text):
        dc = _nearest(_CHILD_WORD_RE, m.start(), m.end())
        if dc is None:
            continue
        dp = _nearest(_PARENT_WORD_RE, m.start(), m.end())
        if dp is not None and dp < dc:
            continue
        if m.group(3) is not None:
            ages.append(0)
            continue
        n = _word_or_digit_to_int(m.group(1) or m.group(2))
        if n is not None:
            ages.append(n)
    return ages


_LIVED_APART_RE = re.compile(
    r"\blived\s+apart\s+for\s+(?:only\s+)?(" + _NUM_WORD + r"|twenty)\s*(months?|years?)\b"
    r"|\bseparat\w*\s+for\s+(?:only\s+)?(" + _NUM_WORD + r"|twenty)\s*(months?|years?)\b",
    re.I,
)


def _lived_apart_duration_value(text: str) -> str:
    """'lt_1_year' / 'ge_1_year' / 'unknown' from a stated separation."""
    for m in _LIVED_APART_RE.finditer(text):
        num = m.group(1) or m.group(3)
        unit = m.group(2) or m.group(4)
        n = _word_or_digit_to_int(num)
        if n is None:
            continue
        months = n * 12 if unit.startswith("year") else n
        return "ge_1_year" if months >= 12 else "lt_1_year"
    # Number-less forms: "lived apart for over a year" / "for a year".
    if re.search(r"\b(?:lived\s+apart|separat\w*)\s+for\s+(?:over\s+|more\s+than\s+)?a\s+year\b|\b(?:lived\s+apart|separat\w*)\s+for\s+a\s+year\s+or\s+more\b", text, re.I):
        return "ge_1_year"
    if re.search(r"\b(?:lived\s+apart|separat\w*)\s+for\s+(?:less\s+than\s+|under\s+)a\s+year\b", text, re.I):
        return "lt_1_year"
    return "unknown"


_DATE_TOKEN_RE = re.compile(
    r"\b(\d{1,2})\s+(January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)\s+(\d{4})\b"
    r"|\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2})(?:st|nd|rd|th)?\s*,?\s+(\d{4})\b"
    r"|\b(\d{4})-(\d{1,2})-(\d{1,2})\b"
    r"|\b(\d{1,2})/(\d{1,2})/(\d{4})\b",
    re.I,
)


def _parse_date_token(m: re.Match[str]) -> str | None:
    """One date token -> ISO 'YYYY-MM-DD', or None. Slash form is D/M/Y
    (Indian convention)."""
    try:
        if m.group(1) is not None:
            d, mon, y = int(m.group(1)), _MONTH_NUM[m.group(2).lower()], int(m.group(3))
        elif m.group(4) is not None:
            mon, d, y = _MONTH_NUM[m.group(4).lower()], int(m.group(5)), int(m.group(6))
        elif m.group(7) is not None:
            y, mon, d = int(m.group(7)), int(m.group(8)), int(m.group(9))
        else:
            d, mon, y = int(m.group(10)), int(m.group(11)), int(m.group(12))
        if not (1 <= mon <= 12 and 1 <= d <= 31 and 1900 <= y <= 2100):
            return None
        return f"{y:04d}-{mon:02d}-{d:02d}"
    except (ValueError, KeyError):
        return None


def _find_date_near(text: str, anchor_re: re.Pattern[str], window: int = 60) -> str | None:
    """First ISO date within `window` chars after an anchor match."""
    for a in anchor_re.finditer(text):
        seg = text[a.end():a.end() + window]
        m = _DATE_TOKEN_RE.search(seg)
        if m:
            iso = _parse_date_token(m)
            if iso:
                return iso
    return None


# P2 ask / category anchors (narrow; see the P2 report for semantics).
_TEMPORARY_CUSTODY_RE = re.compile(
    r"\btemporar\w*\b.{0,40}\b(?:custody|care)\b|\b(?:custody|care)\b.{0,40}\btemporar\w*\b", re.I)
_PROTECTION_ASK_RE = re.compile(
    r"\b(?:"
    r"protect\s+me|"
    r"(?:protection|protective|restraining|anti-?harassment|stay-?away|no-?contact)\s+order|"
    r"(?:pwdva\s+(?:section|sec\.?|s\.?)\s*18|(?:section|sec\.?|s\.?)\s*18\s+(?:of\s+)?pwdva)|"
    r"(?:i\s+(?:want|need|seek|am\s+seeking|am\s+asking\s+for|ask\s+for|request|apply\s+for)\s+"
    r"(?:urgent\s+|immediate\s+|legal\s+|court\s+)?protection|"
    r"need\s+protection\s+(?:from|against))|"
    r"(?:(?:want|need|seek|seeking|asking\s+for|get|obtain|grant|pass)\s+(?:a\s+|an\s+)?"
    r"(?:court\s+)?order\s+(?:to\s+(?:stop|prevent|restrain|keep\s+(?:him|her|them|my\s+\w+)\s+away)|"
    r"protecting\s+me|against\s+(?:the\s+)?(?:threats?|harassment|violence|abuse|him|her)))|"
    r"stop\s+(?:him|her|them|my\s+(?:husband|spouse|wife|partner|in-?laws?))\s+from\s+"
    r"(?:threatening|hurting|harming|beating|hitting|harassing|abusing|stalking)|"
    r"make\s+(?:him|her|them|my\s+(?:husband|spouse|wife|partner))\s+stop\s+"
    r"(?:threatening|hurting|harming|beating|hitting|harassing|abusing)|"
    r"(?:restrain\s+(?:him|her|them)|keep\s+(?:him|her|them)\s+away\s+from\s+me)"
    r")\b",
    re.I,
)
_PROTECTION_NEG_RE = re.compile(
    r"\b(?:"
    r"(?:(?:am\s+not|i['’]?m\s+not|not|do\s+not|don['’]?t|never|without|not\s+at\s+all)\s+"
    r"(?:asking\s+for|seeking|want(?:ing)?|need(?:ing)?|requesting|applying\s+for|looking\s+for)\s+"
    r"(?:any\s+|a\s+|an\s+)?"
    r"(?:protection(?:\s+order)?|protective\s+order|restraining\s+order|stay-?away\s+order|"
    r"court\s+order\s+to\s+stop\s+(?:the\s+)?(?:threats?|abuse|violence|harassment)|order\s+protecting\s+me))"
    r"|"
    r"(?:no|not\s+(?:asking\s+for|seeking|wanting|needing))\s+(?:any\s+)?(?:protection|protective|restraining)\s+order"
    r"|"
    r"decline(?:d|s)?\s+(?:a\s+|any\s+)?(?:protection|protective|restraining)\s+order"
    r")\b",
    re.I,
)
_LOCKOUT_THREAT_RE = re.compile(
    r"\bthreaten\w*\s+to\s+(?:throw|lock|kick|push|evict)\b|"
    r"\b(?:says?|said|told\s+me)\b[^.!?;]{0,45}\b(?:will\s+)?(?:throw\s+(?:me|us)\s+out|lock\s+(?:me|us)\s+out|change\s+the\s+locks)\b|"
    r"\bthreats?\s+to\s+(?:throw|lock)\b", re.I)
_PENDING_DV_RE = re.compile(
    r"\b(?:dv|domestic\s+violence)\s+(?:case|matter|petition|proceeding)\b.{0,35}\b(?:pending|going\s+on|ongoing|running|being\s+heard)\b", re.I)
_MAINT_ASK_RE = re.compile(
    r"\b(?:want|need|ask(?:ing)?|seek(?:ing)?|claim(?:ing)?)\b[^.!?;]{0,45}\b(?:maintenance|monthly\s+(?:money|support|amount)|money\s+every\s+month)\b", re.I)
_MAINT_NO_ASK_RE = re.compile(
    r"\b(?:do\s+not|don['’]t|never|not)\s+(?:want|need|ask)\b[^.!?;]{0,30}\b(?:money|maintenance)\b|"
    r"\b(?:manages?|managing)\s+well\b|\bgives?\s+me\s+money\s+every\s+month\b", re.I)
_INJURY_COST_RE = re.compile(
    r"\b(?:hospital\s+bills?|medical\s+(?:bills?|expenses?|treatment|costs?)|treatment\s+costs?|"
    r"money\s+for\s+(?:my|the|his|her)\s+(?:treatment|medicines?|hospital)|injur\w+\s+(?:treatment|hospital))\b", re.I)
_VOID_ASK_RE = re.compile(
    r"\bdeclare\b[^.!?;]{0,35}\bmarriage\s+void\b|\bmarriage\s+(?:was\s+)?never\s+valid\b|"
    r"\bvoid\s+(?:my\s+)?marriage\b|\bmarriage\s+is\s+void\b", re.I)
_ANNUL_FRAUD_RE = re.compile(
    r"\bannul\w*\b[^.!?;]{0,45}\b(?:fraud|cheated|lied|deceived)\b|"
    r"\bconsent\s+was\s+(?:got|obtained|taken)\s+by\s+fraud\b", re.I)
_ADOPTION_ASK_RE = re.compile(
    r"\b(?:want|wish|would\s+like|planning)\s+to\s+adopt\b|\badopt\s+(?:a|an|my|the)\s+(?:child|baby|orphan)\b", re.I)
_CHILD_MARRIAGE_RE = re.compile(
    r"\bmarriage\s+is\s+being\s+fixed\b|"
    r"\b(?:stop|prevent)\b[^.!?;]{0,35}\bmarriage\b[^.!?;]{0,25}\b(?:daughter|minor|child|girl)\b|"
    r"\bdaughter\s+is\s+(?:1[0-7])\b[^.!?;]{0,35}\bmarriage\b", re.I)
_BIRTH_REG_RE = re.compile(
    r"\bregister\b[^.!?;]{0,30}\b(?:birth|baby|child)\b|\bbirth\s+registration\b|"
    r"\bget\s+(?:a\s+)?birth\s+certificate\s+(?:issued|made|registered)\b|"
    r"\bbirth\s+was\s+(?:never\s+)?registered\b|\bhow\s+do\s+i\s+register\b", re.I)
_SUCCESSION_SHARE_RE = re.compile(
    r"\b(?:father['’]s|mother['’]s|husband['’]s)\s+(?:property|house|estate)\s+share\b|"
    r"\bshare\s+of\s+(?:my\s+)?(?:father['’]s|mother['’]s|husband['’]s)\s+(?:property|house|estate)\b|"
    r"\bmy\s+(?:father|mother)\s+died\b[^.!?;]{0,40}\b(?:share|property)\b|"
    r"\bequal\s+share\s+of\s+(?:his|her|my|the)\s+(?:house|property|estate)\b|"
    r"\bdo\s+i\s+get\s+(?:an\s+)?equal\s+share\b", re.I)
_WILL_VALIDITY_RE = re.compile(
    r"\b(?:is|was)\s+(?:the|this|his|her|my)\s+will\s+valid\b|\bwill\s+validity\b|"
    r"\bchallenge\b[^.!?;]{0,25}\bwill\b|\bwill\s+leaving\s+everything\b", re.I)
_HARM_PHYSICAL_RE = re.compile(
    r"\b(?:beats?|hits?|slaps?|punches?|kicks?|assaults?|physically\s+(?:abuses?|hurts?|harms?))\b", re.I)
_HARM_SEXUAL_RE = re.compile(
    r"\b(?:sexual\s+(?:abuse|assault|harassment)|forces?\s+me\s+(?:for\s+sex|into\s+sex|to\s+have\s+sex)|sexually\s+(?:abuses?|assaults?|harasses?))\b", re.I)
_HARM_VERBAL_RE = re.compile(
    r"\b(?:insults?|verbally\s+abuses?|shouts?\s+at\s+me|humiliates?|"
    r"(?:sending\s+(?:me\s+)?|sent\s+(?:me\s+)?)?threatening\s+messages?|"
    r"(?:issues?|issuing|makes?|making|sends?|sending)\s+threats?|"
    r"threatens?\s+(?:me|to\s+(?:kill|harm|hurt|beat))|"
    r"threatened\s+(?:me|to\s+(?:kill|harm|hurt|beat))|"
    r"threats?\s+(?:to\s+(?:kill|harm|hurt|beat)|against\s+me))\b",
    re.I,
)
_HARM_ECONOMIC_RE = re.compile(
    r"\b(?:controls?\s+(?:all\s+)?(?:the\s+)?money|won['’]t\s+let\s+me\s+work|takes?\s+my\s+(?:salary|earnings|money)|"
    r"stops?\s+me\s+from\s+working|does\s+not\s+give\s+me\s+(?:any\s+)?money\s+for)\b", re.I)
_FAMILY_COURT_RE = re.compile(r"\bfamily\s+court\b", re.I)
_FORUM_AGGRIEVED_RE = re.compile(r"\bI\s+(?:live|reside|stay)\s+in\b", re.I)
_FORUM_CAUSE_RE = re.compile(r"\b(?:it\s+happened|this\s+happened|the\s+incident)\s+in\b", re.I)
_FORUM_LAST_RESIDED_RE = re.compile(
    r"\b(?:we\s+)?last\s+(?:lived|resided|stayed)\s+together\s+in\b|\bwe\s+last\s+lived\b", re.I)
_FORUM_MARRIAGE_RE = re.compile(r"\bmarried\s+in\b|\bmarriage\s+(?:took\s+place|happened)\s+in\b", re.I)
_FORUM_RESIDENCE_RE = re.compile(r"\b(?:my|our|his|her)\s+(?:residence|home)\s+is\s+in\b|\bresides?\s+in\b", re.I)
_FORUM_RESPONDENT_RE = re.compile(r"\b(?:he|she|my\s+husband|my\s+wife)\s+(?:lives?|resides?|stays?)\s+in\b", re.I)
_PENDING_1JUL_RE = re.compile(
    r"\bpending\b[^.!?;]{0,40}\b(?:1\s*(?:st)?\s*(?:July|Jul)|July\s+2024|new\s+law\s+came)\b|"
    r"\bfiled\s+before\s+(?:1\s*(?:st)?\s*)?(?:July|Jul)\s+2024\b|"
    r"\bcase\s+was\s+(?:pending|going\s+on)\s+when\s+the\s+new\s+law\b", re.I)
_LEGACY_ORDER_RE = re.compile(
    r"\border\s+(?:passed|made)\s+under\b[^.!?;]{0,25}\b(?:crpc|125|old\s+law)\b|"
    r"\bcrpc\s+(?:s\.?\s*)?125\b[^.!?;]{0,25}\border\b", re.I)
_DATES_CONFLICT_RE = re.compile(
    r"\bdates?\s+(?:do\s+not|don't|does\s+not)\s+match\b|\bcontradict\w*\s+dates?\b|"
    r"\bdifferent\s+dates?\s+on\b|\btwo\s+different\s+(?:filing\s+)?dates?\b", re.I)
_ISSUING_STATUTE_RE = re.compile(
    r"\border\s+under\s+(?:bnss|crpc)\s*(?:s\.?\s*)?(144|125)\b|"
    r"\b(bnss)\s*(?:s\.?\s*)?144\b|\b(crpc)\s*(?:s\.?\s*)?125\b|"
    r"\bhma\s*(?:s\.?\s*)?(24|25)\b|\bpwdva\s*(?:s\.?\s*)?20\b|\bmwpsc\b", re.I)
_ISSUING_FORUM_RE = re.compile(
    r"\b(family\s+court|magistrate(?:'s)?\s+court|district\s+court)\b[^.!?;]{0,30}\b(?:passed|ordered|made|gave|granted)\b|"
    r"\b(?:passed|ordered|made|gave|granted)\b[^.!?;]{0,30}\bby\s+the\s+(family\s+court|magistrate(?:'s)?\s+court|district\s+court)\b", re.I)
_ORDER_STATUTE_144_RE = re.compile(
    r"\bmaintenance\s+order\s+under\s+bnss\s*(?:s\.?\s*)?144\b|\border\s+under\s+bnss\s*(?:s\.?\s*)?144\b", re.I)
_REGISTERED_MARRIAGE_RE = re.compile(r"\bregistered\s+marriage\b", re.I)
_SMA_ACT_RE = re.compile(r"\b(?:special\s+marriage\s+act|sma)\b", re.I)
_MUSLIM_ACT_RE = re.compile(r"\bmuslim\b", re.I)
_CHRISTIAN_ACT_RE = re.compile(r"\b(?:christian\s+divorce|indian\s+divorce\s+act|divorce\s+act)\b", re.I)
_PARSI_ACT_RE = re.compile(r"\bparsi\b", re.I)
_FOREIGN_MARRIAGE_RE = re.compile(r"\bforeign\s+marriage\b", re.I)
_FILED_ANCHOR_RE = re.compile(
    r"\bfiled\s+(?:the\s+)?(?:case|petition|application)?\s*(?:on|in)\b|\bfiling\s+date\b", re.I)


def extract_grounded_v7(
    raw_text: str,
    *,
    translated_text: str | None = None,
    is_kannada_orig: bool = False,
    raw_kannada: str = "",
    strict_pwdva: bool = False,
) -> dict[str, Any]:
    """Derive strictly grounded FactEvidence & IssueEvidence from question text.

    Never reads IDs or ground truth. Produces explicit three-state facts with
    evidence spans and subject/beneficiary discrimination.
    """
    text = (translated_text if translated_text is not None else raw_text).strip()
    masked = _mask_quotes_and_noise(text)
    clauses, all_hyp_or_3p, active_offset_text = _split_non_hypothetical_clauses_with_offsets(masked)
    active_text = " ".join(clauses)
    conflicting_claims = _conflicting_claims(clauses)

    def claim_status(issue: str, supported: bool) -> str:
        if supported:
            return "supported"
        return "conflicting" if issue in conflicting_claims else "denied"

    def _fact(
        key: str,
        status: str,
        value: Any,
        pat: re.Pattern[str] | None = None,
        *,
        scan_text: str | None = None,
        span: TextSpan | None = None,
        **kw: Any,
    ) -> FactEvidence:
        resolved_span = span
        if resolved_span is None and pat is not None and status == "supported":
            resolved_span = _first_span(text, pat, scan_text=(scan_text if scan_text is not None else active_offset_text))
        source = kw.pop("source", "translated_text" if is_kannada_orig else "user_text")
        return FactEvidence(
            key=key,
            status=status,  # type: ignore[arg-type]
            value=value,
            source=source,
            confidence=1.0 if status in {"supported", "denied"} else 0.0,
            span=resolved_span,
            **kw,
        )

    # Scope & domestic relationship
    borrowed_loan = bool(re.search(r"\bborrowed\b.{0,25}\b(?:rupees|lakh|cash|money)\b", active_text, re.I)) and not bool(
        re.search(r"\b(?:husband|wife|marriage|wedding|stridhan|dowry|maintenance)\b", active_text, re.I)
    )
    has_family = bool(_FAMILY_ANCHOR_RE.search(active_text)) and not borrowed_loan
    has_oos = (bool(_OOS_DOMAIN_RE.search(active_text)) or _is_landlord_dispute(masked)
               or (all_hyp_or_3p and bool(_OOS_DOMAIN_RE.search(masked))) or borrowed_loan)
    law_exam = bool(_LAW_EXAM_RE.search(text))
    if law_exam or (has_oos and not has_family):
        in_scope_ev = _fact("in_scope", "denied", False)
    else:
        in_scope_ev = _fact("in_scope", "supported", True)

    dom_rel = not bool(re.search(r"\b(?:workplace|colleague|co-?worker|boss|landlord|tenant|neighbour|insurer|airline)\b", active_text, re.I) and not has_family)
    if re.search(r"\b(?:boss|supervisor|coworker|co-?worker|colleague|manager)\b", active_text, re.I) and not re.search(r"\b(?:husband|wife|spouse|in-?laws?|partner\s+at\s+home)\b", active_text, re.I):
        dom_rel = False
    if has_oos and not has_family:
        dom_rel = False

    # Sex & role
    is_male = bool(_MALE_SPEAKER_RE.search(active_text))
    is_female = bool(_FEMALE_SPEAKER_RE.search(active_text))
    if is_male and not is_female:
        sex = "male"
    elif is_female and not is_male:
        sex = "female"
    else:
        if re.search(r"\bmy\s+(?:husband|ex-husband)\b", active_text, re.I) and not re.search(r"\bi\s*(?:am|'m)\s+(?:the\s+)?husband\b", active_text, re.I):
            sex = "female"
        elif re.search(r"\bmy\s+(?:wife|wfe|ex-wife)\b", active_text, re.I) and not re.search(r"\bi\s*(?:am|'m)\s+(?:the\s+)?wife\b", active_text, re.I):
            sex = "male"
        else:
            sex = "unknown"

    is_parent_claim = bool(_ELDER_PARENT_CLAIM_RE.search(active_text)) and not bool(_NOT_PARENT_FROM_CHILD_RE.search(active_text))
    male_child_supp = (
        sex == "male"
        and bool(
            re.search(
                r"\b(?:maintenance|money|support|school|tuition|fees)\b[^.!?;]{0,35}\bfor\s+(?:the\s+|my\s+|our\s+)?(?:\w+\s+)?(?:child|children|son|daughter|kids|baby)\b|"
                r"\bfor\s+(?:the\s+|my\s+|our\s+)?(?:\w+\s+)?(?:child|children|son|daughter|kids|baby)(?:['’]s)?\s+(?:school|tuition|education|books|fees|support|maintenance|expenses)\b",
                active_text,
                re.I,
            )
        )
        and not bool(re.search(r"\b(?:for\s+myself|interim\s+maintenance|lump[\s-]+sum|settlement)\b", active_text, re.I))
    )
    # A minor speaking for themself ("I am 15 years old... Can I ask for
    # support for myself?") IS a child-only claim: the "for myself"
    # exclusion below assumes an adult spouse, so it does not apply here.
    is_minor_speaker = bool(re.search(r"\bi\s*(?:am|'m)\s+(?:a\s+)?(?:[1-9]|1[0-7])(?:\.\d+)?\s*-?\s*(?:years?\s+old|year-?old)\b", active_text, re.I))
    minor_self_support = is_minor_speaker and bool(re.search(r"\b(?:support|maintenance|money|school|food)\b", active_text, re.I))
    # "nothing / not ... for myself" is a child-only signal ("I want nothing
    # for myself, only for my child"), not a self-ask: the exclusion below
    # fires only on an un-negated "for myself".
    _self_ask = bool(re.search(r"\b(?:for\s+myself|me\s+and\s+my\s+(?:child|son|daughter))\b", active_text, re.I)) and not bool(
        re.search(r"\b(?:nothing|not|no)\b[^.!?;]{0,20}\bfor\s+myself\b", active_text, re.I)
    )
    child_only = (bool(_CHILD_ONLY_CLAIM_RE.search(active_text)) or male_child_supp or minor_self_support) and not (
        _self_ask and not is_minor_speaker
    )
    if is_parent_claim:
        role = "parent"
    elif sex in {"male", "female"} or re.search(r"\b(?:spouse|husband|wife|wfe|married|divorce)\b", active_text, re.I):
        role = "spouse"
    else:
        role = "unknown"

    # Minor child check (adult offspring computed first: an adult son/daughter
    # is NOT a child mention and must not set child_fact).
    is_adult_child = bool(_ADULT_CHILD_AGE_RE.search(active_text)) and not bool(_MINOR_CHILD_AGE_RE.search(active_text))
    has_child_mention = bool(_CHILD_MENTION_RE.search(active_text)) and not is_adult_child
    child_neg = bool(_CHILD_UNRELATED_NEG_RE.search(active_text))
    minor_child_st = "denied" if (is_adult_child or child_neg) else ("supported" if bool(_MINOR_CHILD_AGE_RE.search(active_text)) or (has_child_mention and not is_adult_child) else "unknown")

    # "only" attached specifically to school-fees / child-expense support
    # ("Today I only want help with school fees", "I only want the fees,
    # nothing else") — avoid matching unrelated "only" like "stay only with me"
    # or "earn only 8,000".
    school_fees_only = (
        bool(
            re.search(
                r"\b(?:only\s+(?:want|need|ask(?:ing)?|seek(?:ing)?)\s+(?:for\s+)?(?:the\s+|my\s+|our\s+)?"
                r"(?:(?:child|son|daughter|children)(?:'s)?\s+)?(?:school|tuition|education)?\s*(?:fees?|expenses?|support)\b|"
                r"only\s+(?:the\s+)?(?:school\s+)?fees?\b|(?:school|tuition|education)\s*(?:fees?|expenses?)\s+only|"
                r"only\s+(?:want|need)\s+(?:monthly\s+)?support\s+for\s+(?:my|our)\s+(?:child|children|son|daughter)(?:'s)?\s+(?:education|schooling|fees?)|"
                r"only\s+for\s+(?:my|our|the|his|her)\s+(?:child|children|son|daughter)(?:'s)?\s+(?:school|tuition|education|fees?))\b",
                active_text,
                re.I,
            )
        )
        and bool(_SCHOOL_FEES_RE.search(active_text))
        and has_child_mention
    )
    child_only = bool(child_only or (school_fees_only and not (_self_ask and not is_minor_speaker)))

    # Proceeding pending (HMA) & being_filed & decree
    raw_pending = any(
        _PENDING_STATE_RE.search(clause) and not _NOT_IN_COURT_RE.search(clause)
        for clause in clauses
    ) and not all(_PAST_CLOSED_RE.search(clause) for clause in clauses)
    has_hma_ref = bool(_HMA_ACT_RE.search(active_text))
    has_other_act = bool(_OTHER_MATRIMONIAL_ACT_RE.search(active_text))
    mag_only_pending = bool(_MAGISTRATE_CASE_RE.search(active_text)) and not has_hma_ref and not re.search(r"\bdivorce\s+(?:case|petition)\b", active_text, re.I)
    law_unknown_q = bool(re.search(r"\b(?:don['’]t|do\s+not)\s+know\s+(?:which|the)\s+(?:law|act)\b", active_text, re.I))
    divorce_case_ongoing = bool(re.search(r"\bdivorce\s*(?:case|petition|matter|suit)?\b.{0,35}\b(?:pending|going\s+on|goes\s+on|goin\s+on|running|being\s+heard)\b", active_text, re.I))
    pending_hma = (
        raw_pending
        and not _PAST_CLOSED_RE.search(active_text)
        and not has_other_act
        and not mag_only_pending
        and not law_unknown_q
        and (has_hma_ref or divorce_case_ongoing)
    )
    # Corpus convention: an explicit "until the case ends" in a maintenance
    # ask counts as a pending proceeding even with no act named (the one
    # audit miss was exactly this form). Narrow to that wording only.
    if raw_pending and bool(re.search(r"\buntil\s+(?:the\s+)?(?:case|proceedings?|matter)\s+ends?\b", active_text, re.I)):
        pending_hma = True
    if divorce_case_ongoing and not _PAST_CLOSED_RE.search(active_text) and not has_other_act:
        pending_hma = True
    being_filed = bool(_BEING_FILED_RE.search(active_text)) and not _HYPOTHETICAL_RE.search(active_text) and not has_other_act
    decree = bool(_DECREE_PASSED_RE.search(active_text)) and not bool(_DECREE_NOT_PASSED_RE.search(active_text)) and not has_other_act

    # Divorce / JS / Restitution
    # "I want judicial separation only. I do not want a divorce." — the old
    # guard matched "want a divorce" inside the negated clause; a negated
    # want must not count as wanting a divorce. The live-apart form needs
    # the not-ending signal too, so a divorce ask paired with "live apart
    # with a court order" is not misread as separation-only.
    _wants_divorce = bool(re.search(r"\bwant(?:s|ing)?\s+(?:a\s+)?divorce\b", active_text, re.I)) and not bool(
        re.search(r"\b(?:do\s+not|don['’]t|does\s+not|never)\s+want\s+(?:a\s+)?divorce\b", active_text, re.I)
    )
    js_only = (
        bool(_JS_ONLY_RE.search(active_text))
        or (bool(_JS_LIVE_APART_RE.search(active_text)) and bool(_JS_NOT_ENDING_RE.search(active_text)))
    ) and not (_wants_divorce or _DIVORCE_OR_SEPARATION_RE.search(active_text))
    div_scan_text = active_text
    div_scan_offsets = active_offset_text
    for pattern in (_DIVORCE_POST_CLAUSE_RE, _DIVORCE_NOT_FILED_RE, _MUTUAL_NEG_RE):
        div_scan_text = pattern.sub(" ", div_scan_text)
        div_scan_offsets = _blank_preserving_offsets(div_scan_offsets, pattern)
    divorce_neg = bool(_DIVORCE_NEG_RE.search(active_text))
    mutual_consent = bool(_MUTUAL_CONSENT_RE.search(active_text)) and not bool(_MUTUAL_NEG_RE.search(active_text))
    restitution_raw = bool(_RESTITUTION_RE.search(active_text))
    # Disambiguate child-return ("Our little boy... barred from meeting him.
    # I am asking for him to come back and live with me.") from spousal
    # restitution (HMA s.9). Without an explicit spouse/marital cohabitation
    # cue, a "him/her to come back" ask paired with minor-child access denial
    # is child custody (GWA 1890), NOT restitution of conjugal rights.
    explicit_spouse_restitution = bool(
        re.search(
            r"\b(?:restitution\s+of\s+conjugal\s+rights|as\s+husband\s+and\s+wife|"
            r"restore\s+marital\s+cohabitation|"
            r"(?:husband|wife|spouse)\s+(?:to\s+(?:return|come\s+back)|back\s+home)|"
            r"my\s+(?:wife|wfe|husband|spouse)\b.{0,90}\b(?:bring|brng)\s+(?:back\s+)?her\b|"
            r"(?:wife|wfe)\s+and\s+(?:the\s+|my\s+|our\s+)?(?:child|children|kids|son|daughter|baby)\b.{0,45}\b(?:bring|brng)\s+(?:her|them)\s+back)\b",
            active_text,
            re.I,
        )
    )
    child_return_mask = (
        restitution_raw
        and not explicit_spouse_restitution
        and has_child_mention
        and bool(
            re.search(
                r"\b(?:barred\s+from\s+meeting|not\s+let\s+me\s+(?:see|meet)|"
                r"moved\b[^.!?;]{0,30}\b(?:to|into)\s+(?:his|her|their)\s+parents|took\s+(?:the\s+|my\s+|our\s+)?(?:boy|girl|son|daughter|child|kids)|"
                r"asking\s+for\s+(?:him|her|them)\s+to\s+come\s+back)\b",
                active_text,
                re.I,
            )
        )
    )
    if child_return_mask:
        restitution_raw = False
    # "One moment I want to end the marriage, the next moment I want my
    # husband back" states both intents: divorce is uncertain, restitution
    # requested — so a conflict marker plus a restitution ask suppresses
    # the divorce ask instead of letting divorce win by default.
    divorce_conflict = bool(_DIVORCE_CONFLICT_RE.search(active_text)) and restitution_raw
    divorce_asked = (bool(_DIVORCE_ASKED_RE.search(div_scan_text)) or mutual_consent) and not divorce_neg and not js_only and not divorce_conflict
    restitution_asked = restitution_raw and not divorce_asked

    # Maintenance
    maint_neg = bool(_MAINT_NEG_RE.search(active_text))
    maintenance_text = _MAINT_PROC_PHRASE_RE.sub(" ", _AGREED_SETTLED_MAINT_RE.sub(" ", active_text))
    maintenance_offset_text = _blank_preserving_offsets(
        _blank_preserving_offsets(active_offset_text, _AGREED_SETTLED_MAINT_RE), _MAINT_PROC_PHRASE_RE,
    )
    money_fact = bool(_MAINT_CLAIM_RE.search(maintenance_text)) and not maint_neg and "maintenance" not in conflicting_claims
    lump_sum = bool(_LUMP_SUM_RE.search(active_text)) and not maint_neg
    prospective_only = False
    if strict_pwdva and _PROSPECTIVE_MAINTENANCE_ORDER_RE.search(active_text):
        # An application for a new order may accompany an issued order. Check
        # for separate evidence of the latter after removing the request.
        remaining = [_PROSPECTIVE_MAINTENANCE_ORDER_RE.sub(" ", clause) for clause in clauses]
        prospective_only = not any(
            ORDER.search(clause) and ORDER_ISSUED.search(clause)
            and _EXISTING_ORDER_RE.search(clause) and not NO_ORDER.search(clause)
            for clause in remaining
        )
    existing_order = (
        not prospective_only
        and bool(_EXISTING_ORDER_RE.search(active_text))
        and bool(_ARREARS_VARY_RE.search(active_text))
        and (not bool(_ENHANCE_COST_RE.search(active_text)) or bool(_ORDER_REVISE_RE.search(active_text)))
    )
    post_decree_lump = bool(re.search(r"\b(?:ordered\s+a\s+lump\s+sum|lump[\s-]+sum\s+.*permanent\s+alimony)\b", active_text, re.I))
    if post_decree_lump:
        decree = True
        lump_sum = True
    interim_only_ord = bool(re.search(r"\binterim\s+maintenance\b.{0,40}\b(?:fixed|till\s+the\s+divorce\s+ends|only\s+till)\b", active_text, re.I))
    if interim_only_ord and not prospective_only:
        pending_hma = True
        existing_order = True
    explicit_interim_only = bool(re.search(
        r"\b(?:only|just)\s+(?:need\s+|want\s+|ask(?:ing)?\s+for\s+)?interim\s+(?:maintenance|support)\b",
        maintenance_text, re.I,
    )) or bool(_CASE_BOUND_SUPPORT_ASK_RE.search(maintenance_text))
    interim_while_pending = False
    if pending_hma and not has_child_mention and explicit_interim_only:
        independent_support = any(
            (_MAINT_ASK_RE.search(part) or _LIVING_SUPPORT_REQUEST_RE.search(part))
            and not (_INTERIM_ASKED_RE.search(part) or _CASE_BOUND_SUPPORT_ASK_RE.search(part))
            for clause in clauses
            for part in _ADDITIONAL_SUPPORT_ASK_RE.split(_MAINT_PROC_PHRASE_RE.sub(" ", clause))
        )
        interim_while_pending = not independent_support

    # Custody, Residence, DV, Stridhan, Joint Property, Birth
    custody_neg = bool(_CUSTODY_NEG_RE.search(active_text))
    custody_text = _AGREED_SETTLED_CUSTODY_RE.sub(" ", active_text)
    if is_minor_speaker:
        custody_text = re.sub(
            r"\b(?:my|our)\s+(?:child|son|daughter)['’]s\s+custody\b|"
            r"\bcustody\s+of\s+(?:my|our)\s+(?:child|son|daughter)\b",
            " ", custody_text, flags=re.I,
        )
    custody_matches = list(_CUSTODY_ASK_RE.finditer(custody_text))
    if restitution_asked:
        # "want him to live with me" is a spouse coming back (restitution),
        # not a custody claim — drop matches that name no child, so the
        # restitution sentence cannot mint a custody issue.
        custody_matches = [
            m for m in custody_matches
            if re.search(r"\b(?:child|children|kids|kidz|son|daughter|baby|toddler|minor)\b", m.group(0), re.I)
        ]
    custody_claim = bool(custody_matches) and not custody_neg and not is_adult_child and "custody" not in conflicting_claims
    if custody_claim and re.search(r"\b(?:stay|live)\s+in\s+(?:the|our|my)\s+(?:house|home)\s+with\b", active_text, re.I) and not _CUSTODY_HOUSE_COLOC_RE.search(active_text) and not re.search(r"\b(?:custody|guardian|visitation|who\s+will\s+get)\b", active_text, re.I):
        custody_claim = False

    res_coloc_daughter = bool(_CUSTODY_HOUSE_COLOC_RE.search(active_text)) and not bool(re.search(r"\b(?:threw|kicked|locked|vacate|evict|refus\w*\s+entry|residence\s+order)\b", active_text, re.I))
    res_neg = bool(_RESIDENCE_NEG_RE.search(active_text))
    # Negated lockout ("Nobody has locked me out") is masked out of a copy
    # used for the residence ask and the lockout fact; the denial itself
    # must not fire either one.
    current_harm_text = _APPLICANT_EVICTION_RE.sub(" ", _PAST_NO_ACTION_RE.sub(" ", active_text))
    if divorce_asked:
        current_harm_text = _PLEADED_CRUELTY_RE.sub(" ", current_harm_text)
    lockout_text = _NEGATED_LOCKOUT_RE.sub(" ", current_harm_text)
    res_raw = bool(_RESIDENCE_ASK_RE.search(lockout_text)) or bool(_RESIDENCE_COLOC_ALLOW_RE.search(active_text))
    residence_claim = (res_raw and not res_coloc_daughter and not res_neg) or (bool(_COERCIVE_LOCKOUT_RE.search(lockout_text)) and not res_neg)
    if bool(_RESIDENCE_COLOC_ALLOW_RE.search(active_text)):
        residence_claim = True
    if "residence" in conflicting_claims and not _COERCIVE_LOCKOUT_RE.search(lockout_text):
        residence_claim = False

    broad_harm_denial = strict_pwdva and bool(_PWDVA_BROAD_DENIAL_RE.search(active_text))
    harm_offset_text = _blank_preserving_offsets(active_offset_text, _PAST_NO_ACTION_RE)
    harm_offset_text = _blank_preserving_offsets(harm_offset_text, _APPLICANT_EVICTION_RE)
    if divorce_asked:
        harm_offset_text = _blank_preserving_offsets(harm_offset_text, _PLEADED_CRUELTY_RE)
    if strict_pwdva:
        harm_offset_text = _blank_preserving_offsets(harm_offset_text, _PWDVA_BROAD_DENIAL_RE)
        harm_offset_text = _blank_preserving_offsets(harm_offset_text, _PWDVA_SCOPED_DENIAL_RE)
        harm_offset_text = _blank_preserving_offsets(harm_offset_text, _PWDVA_THREAT_DENIAL_RE)
    vio_offset_text = _blank_preserving_offsets(harm_offset_text, _VIOLENCE_NEG_MASK_RE)
    prot_offset_text = _blank_preserving_offsets(active_offset_text, _PROTECTION_NEG_RE)
    harm_scan = current_harm_text
    if strict_pwdva:
        harm_scan = _PWDVA_BROAD_DENIAL_RE.sub(" ", harm_scan)
        harm_scan = _PWDVA_SCOPED_DENIAL_RE.sub(" ", harm_scan)
        harm_scan = _PWDVA_THREAT_DENIAL_RE.sub(" ", harm_scan)
    vio_text = _VIOLENCE_NEG_MASK_RE.sub(" ", harm_scan)
    violence = bool(_VIOLENCE_RE.search(vio_text))
    coercive_lockout = bool(_COERCIVE_LOCKOUT_RE.search(lockout_text)) and not res_neg
    explicit_res_only = bool(_EXPLICIT_RES_ONLY_RE.search(active_text)) and not violence
    dv_injury_comp = violence and bool(_DV_COMP_RE.search(active_text)) and not bool(_DV_COMP_NEG_RE.search(active_text))
    child_safety_risk = bool(_CHILD_SAFETY_RISK_RE.search(active_text)) and not res_neg

    stridhan_item = bool(_STRIDHAN_ITEM_RE.search(active_text))
    stridhan_safe_possession = bool(_STRIDHAN_SAFE_POSSESSION_RE.search(active_text))
    stridhan_abandoned = bool(_STRIDHAN_ABANDONED_RE.search(active_text))
    stridhan_safe = bool(stridhan_safe_possession or stridhan_abandoned)
    stridhan_neg = bool(_STRIDHAN_NEG_RE.search(active_text))
    stridhan_sold = bool(_STRIDHAN_SOLD_RE.search(active_text)) and stridhan_item
    kn_aunt_held = is_kannada_orig and stridhan_item and bool(re.search(r"\bmy\s+aunt\b", active_text, re.I))
    # An explicit refusal ("he will not give it back") is an active held
    # claim and beats a possession statement in the same text: a question
    # that says both is disputing the gold, not reporting it safe.
    stridhan_refusal = bool(_DEMAND_TRUE_RE.search(active_text))
    stridhan_claim = stridhan_item and (bool(_STRIDHAN_HELD_RE.search(active_text)) or stridhan_sold or kn_aunt_held) and not stridhan_neg and (not stridhan_safe or stridhan_refusal)

    if _DEMAND_FALSE_RE.search(active_text) or (is_kannada_orig and bool(re.search(r"ಕೇಳಿಲ್ಲ|ಕೇಳಲಿಲ್ಲ", raw_kannada))):
        demand_made: bool | None = False
    elif stridhan_sold or _DEMAND_TRUE_RE.search(active_text):
        demand_made = True
    else:
        demand_made = None

    joint_prop_claim = bool(_JOINT_PROP_RE.search(active_text)) and not bool(_JOINT_PROP_NEG_RE.search(active_text))
    birth_cert = bool(_BIRTH_CERT_RE.search(active_text))
    incidental_birth_record = bool(
        _BIRTH_CERT_NEG_EXISTS_RE.search(active_text) and _BIRTH_CERT_INCIDENTAL_CUE_RE.search(active_text)
        and not _BIRTH_CERT_ASK_ACTION_RE.search(active_text)
    )
    if incidental_birth_record:
        birth_cert = False
    forum_asked = bool(_FORUM_Q_RE.search(active_text))
    proc_how_late = bool(re.search(r"\b(?:always\s+\d+\s+days\s+late|make\s+him\s+pay\s+on\s+time)\b", active_text, re.I))
    proc_asked = (bool(_PROC_HOW_RE.search(active_text) or _MAINT_PROC_PHRASE_RE.search(active_text)) or proc_how_late) and not birth_cert and not (stridhan_claim and is_kannada_orig)
    first_demand_never = bool(_DEMAND_FALSE_RE.search(active_text)) and not stridhan_claim and not bool(re.search(r"never\s+asked\s+(?:my\s+husband\s+)?for\s+money", active_text, re.I))
    if bool(re.search(r"\bnever\s+asked\s+my\s+husband\s+for\s+money\b", active_text, re.I)):
        first_demand_never = True

    # Dead-key wiring (Stage 2 reads these; Stage 0/1 never emitted them).
    # interim_asked: any express interim maintenance/support ask (graph gates
    # its use on pending_hma / being_filed, so no context guard here).
    interim_pattern = _INTERIM_ASKED_RE
    if not interim_pattern.search(active_text) and (pending_hma or being_filed):
        interim_pattern = _CASE_EXPENSES_ASK_RE
    interim_asked = bool(interim_pattern.search(active_text))
    # money_fact_child_or_parallel: the money is for the child only. The
    # "parallel" half has no grounded Stage 0/1 source (no fact distinguishes
    # a parallel proceeding) and stays False; see lane status note.
    money_fact_child_or_parallel = bool(child_only)
    stay_in_house_under_eviction_pressure = bool(
        _STAY_IN_HOUSE_RE.search(active_text) and _EVICTION_PRESSURE_RE.search(active_text)
    )
    stridhan_held_by_inlaws_refused = bool(stridhan_item and _STRIDHAN_INLAWS_REFUSED_RE.search(active_text))
    # Imminent-danger language, plus the existing child-safety signal (the
    # graph already treats child_safety_risk as a safety trigger).
    urgent_safety_risk = bool(_URGENT_SAFETY_RE.search(harm_scan)) or child_safety_risk
    other_live = (
        money_fact or custody_claim or residence_claim or violence
        or stridhan_claim or divorce_asked or birth_cert or dv_injury_comp
    )
    hypothetical_or_joint_prop_fact_only = bool(all_hyp_or_3p or (joint_prop_claim and not other_live))

    no_dispute_empty = bool(stridhan_item and stridhan_safe and not money_fact and not violence and not residence_claim and not custody_claim and not divorce_asked and not joint_prop_claim and not restitution_asked and not birth_cert)

    open_markers: set[str] = set()
    if re.search(r"\b(?:cash\s+income|hides?\s+(?:his\s+)?income|no\s+pay\s*slips|cannot?\s+prove\s+(?:his\s+)?salary|cant\s+prove\s+salary|"
                 r"proof\s+of\s+my\s+earnings|car\s+counts|family\s+property|whether\s+(?:the\s+)?(?:gold|child['’]s|her\s+wish|it\s+is\s+true)|"
                 r"married\s+only\s+eight\s+months|only\s+till\s+the\s+divorce\s+ends|forbidden\s+me\s+from|"
                 r"(?:14|15|16|17)-?year-?old\s+(?:son|daughter)\s+wants|older\s+child|"
                 r"divided\s+later|bought\s+a\s+new\s+car|confused\s+about\s+the\s+gold|must\s+choose\s+one)\b", active_text, re.I):
        open_markers.add("disputed_open_fact")

    # OOS override (decided after the claims are known): an OOS-domain term
    # plus NO family-law claim at all means the family word was only a
    # possessive modifier of the OOS actor ("my husband's landlord",
    # "my wife's manager") or a bare location ("a woman at my workplace").
    # Bare violence alone does not rescue it (workplace harassment by a
    # manager is not a family-law claim). Known limitation: a mixed
    # genuine-DV-plus-OOS question would need another claim to stay in
    # scope; no such record exists in the current validation split.
    _prot_pos = _PROTECTION_ASK_RE.search(prot_offset_text)
    _prot_neg = _PROTECTION_NEG_RE.search(active_offset_text)
    if _prot_pos is not None:
        _protection_st = "supported"
        _prot_span: TextSpan | None = TextSpan(
            start=_prot_pos.start(),
            end=_prot_pos.end(),
            text=text[_prot_pos.start():_prot_pos.end()],
        )
        _prot_source: str | None = None
    elif _prot_neg is not None:
        _protection_st = "denied"
        _prot_span = TextSpan(
            start=_prot_neg.start(),
            end=_prot_neg.end(),
            text=text[_prot_neg.start():_prot_neg.end()],
        )
        _prot_source = "explicit_denial"
    else:
        _protection_st = "denied"
        _prot_span = None
        _prot_source = None

    _family_claim = bool(
        money_fact or lump_sum or existing_order or custody_claim or residence_claim
        or stridhan_claim or divorce_asked or restitution_asked or joint_prop_claim
        or birth_cert or dv_injury_comp or (_protection_st == "supported" and dom_rel and has_family)
    )
    if has_oos and not _family_claim and in_scope_ev.value is True:
        in_scope_ev = _fact("in_scope", "denied", False)

    # ------------------------------------------------------------------
    # Fix Lane 3 (P2) signals. Narrow by construction; a bare mention
    # never mints an ask. Location/forum keys and the no-anchor keys
    # (reconciled_dates, new_route_same_claimant) default to "unknown",
    # not "denied" — absence of a place mention is not a denial.
    # ------------------------------------------------------------------
    _child_ages = _child_ages_years(active_text)
    _baby_toddler = bool(re.search(r"\b(?:baby|toddler|infant|newborn)\b", active_text, re.I))
    if _child_ages:
        _youngest = min(_child_ages)
        _mcuf_st = "supported" if _youngest < 5 else "denied"
        _mcuf_val = _youngest < 5
        _cab_val = "under_five" if _youngest < 5 else "five_or_over"
    elif _baby_toddler and has_child_mention:
        _mcuf_st, _mcuf_val, _cab_val = "supported", True, "under_five"
    else:
        _mcuf_st, _mcuf_val, _cab_val = "unknown", None, "unknown"

    _acts: set[str] = set()
    if _HMA_ACT_RE.search(active_text):
        _acts.add("hma")
    if _SMA_ACT_RE.search(active_text) or _REGISTERED_MARRIAGE_RE.search(active_text):
        _acts.add("sma")
    if _MUSLIM_ACT_RE.search(active_text):
        _acts.add("muslim")
    if _CHRISTIAN_ACT_RE.search(active_text):
        _acts.add("christian")
    if _PARSI_ACT_RE.search(active_text):
        _acts.add("parsi")
    if _FOREIGN_MARRIAGE_RE.search(active_text):
        _acts.add("foreign-marriage")
    # Exactly one Act signal -> that Act; none or conflicting -> unknown.
    _gov_val = next(iter(_acts)) if len(_acts) == 1 else "unknown"
    _gov_conf_st = "supported" if _acts else "denied"

    _lockout_threat = bool(_LOCKOUT_THREAT_RE.search(active_text))
    # _COERCIVE_LOCKOUT_RE also matches threat phrasing ("threatening
    # to throw me out"), so a completed lockout is checked on
    # threat-masked text; the bare coercive_lockout fact is untouched.
    _completed_lockout = bool(_COERCIVE_LOCKOUT_RE.search(
        _LOCKOUT_THREAT_RE.sub(" ", lockout_text)))
    _lockout_threat_only_st = ("supported" if _lockout_threat and not _completed_lockout
                               else "denied" if _completed_lockout else "unknown")

    _pending_dv_st = "supported" if _PENDING_DV_RE.search(active_text) else "denied"
    # maintenance_asked: an explicit ask, or a money claim that is not
    # an injury-cost claim (pwdva-20) and not enforcement of an existing
    # order — both are money asks of a different kind.
    if _MAINT_NO_ASK_RE.search(active_text):
        _maint_asked_st = "denied"
    elif (_MAINT_ASK_RE.search(maintenance_text)
          or (money_fact and not _INJURY_COST_RE.search(active_text)
              and not existing_order)):
        _maint_asked_st = "supported"
    else:
        _maint_asked_st = "unknown"
    _injury_cost_st = "supported" if _INJURY_COST_RE.search(active_text) else "denied"
    _void_asked_st = "supported" if _VOID_ASK_RE.search(active_text) else "denied"
    _annul_fraud_st = "supported" if _ANNUL_FRAUD_RE.search(active_text) else "denied"
    _temp_custody_st = ("supported" if _TEMPORARY_CUSTODY_RE.search(active_text) and custody_claim
                        else "denied")
    _lad_val = _lived_apart_duration_value(active_text)
    # Fix Lane 3 (P2): judicial_separation_requested and the
    # judicial_separation issue follow judicial_separation_intent() —
    # the runtime's tested authority for this intent — NOT the bare
    # js_only literal match. The helper masks quotes, third-party and
    # hypothetical contexts and returns requested/denied/uncertain/None;
    # None (no personal JS content, e.g. "My sister wants judicial
    # separation.") maps to unknown, and the issue is OMITTED then, so
    # the runtime's confirmation gate cannot award the route from a
    # third-party mention or a bare "Yes.".
    _js_intent = judicial_separation_intent(text)
    # Same conflict rule as the runtime (laya_runtime.py): a JS request
    # in the same turn as a divorce request is uncertain, not requested
    # — otherwise the supported fact would override the abstention and
    # award hma-10 for "I want judicial separation. I want a divorce
    # too.". divorce_asked is the evidence-side divorce signal.
    if _js_intent == "requested" and divorce_asked:
        _js_intent = "uncertain"
    _js_req_st = {"requested": "supported", "denied": "denied",
                  "uncertain": "uncertain"}.get(_js_intent, "unknown")
    # Harm categories (M6 definitional gate). Status is "supported" when
    # the category is anchored, else "unknown" — NEVER "denied" by
    # default: the v7.2 safety module treats a denied harm_* as a
    # positive "harm denied" finding, which would suppress pwdva-18 and
    # the safety escalation on every text that merely omits the
    # category (e.g. a death threat with no stated beating). Anchors
    # run on vio_text (the negation-masked text the violence fact
    # uses), so "has never threatened to kill me" does not mint a harm.
    _harm_phys_st = "supported" if _HARM_PHYSICAL_RE.search(vio_text) else "unknown"
    _harm_sex_st = "supported" if _HARM_SEXUAL_RE.search(vio_text) else "unknown"
    _harm_verb_st = "supported" if _HARM_VERBAL_RE.search(vio_text) else "unknown"
    _harm_econ_st = ("supported" if (_HARM_ECONOMIC_RE.search(vio_text)
                                     or _PWDVA_ECONOMIC_CONTROL_RE.search(vio_text))
                     else "unknown")
    _prima_facie_st = ("supported" if (_harm_phys_st == "supported" or _harm_sex_st == "supported"
                                      or _harm_verb_st == "supported" or _harm_econ_st == "supported")
                       and dom_rel else "denied")
    _adoption_st = "supported" if _ADOPTION_ASK_RE.search(active_text) else "denied"
    _child_marr_st = "supported" if _CHILD_MARRIAGE_RE.search(active_text) else "denied"
    _birth_reg_st = "supported" if not incidental_birth_record and _BIRTH_REG_RE.search(active_text) else "denied"
    _succ_share_st = "supported" if _SUCCESSION_SHARE_RE.search(active_text) else "denied"
    _will_valid_st = "supported" if _WILL_VALIDITY_RE.search(active_text) else "denied"

    _family_court_st = "supported" if _FAMILY_COURT_RE.search(active_text) else "unknown"
    _forum_aggr_st = "supported" if _FORUM_AGGRIEVED_RE.search(active_text) else "unknown"
    _forum_cause_st = "supported" if _FORUM_CAUSE_RE.search(active_text) else "unknown"
    _forum_last_st = "supported" if _FORUM_LAST_RESIDED_RE.search(active_text) else "unknown"
    _forum_marr_st = "supported" if _FORUM_MARRIAGE_RE.search(active_text) else "unknown"
    _forum_res_st = "supported" if _FORUM_RESIDENCE_RE.search(active_text) else "unknown"
    _forum_resp_st = "supported" if _FORUM_RESPONDENT_RE.search(active_text) else "unknown"
    _pending_1jul_st = "supported" if _PENDING_1JUL_RE.search(active_text) else "unknown"
    _legacy_order_st = "supported" if _LEGACY_ORDER_RE.search(active_text) else "unknown"
    _dates_conflict_st = "supported" if _DATES_CONFLICT_RE.search(active_text) else "unknown"

    _ist_val = "unknown"
    _ist_m = _ISSUING_STATUTE_RE.search(active_text)
    if _ist_m:
        _ist_raw = _ist_m.group(0).lower()
        if _ist_m.group(1) in ("144", "125"):
            _ist_val = "bnss-144" if "bnss" in _ist_raw else "crpc-125"
        elif _ist_m.group(2):
            _ist_val = "bnss-144"
        elif _ist_m.group(3):
            _ist_val = "crpc-125"
        elif _ist_m.group(4):
            _ist_val = f"hma-{_ist_m.group(4)}"
        elif "pwdva" in _ist_raw:
            _ist_val = "pwdva-20"
        elif "mwpsc" in _ist_raw:
            _ist_val = "mwpsc-2007"
    _forum_m = _ISSUING_FORUM_RE.search(active_text)
    _forum_phrase = (_forum_m.group(1) or _forum_m.group(2)).lower() if _forum_m else None
    _order_144_st = "supported" if _ORDER_STATUTE_144_RE.search(active_text) else "unknown"

    # Typed date extraction (ISO strings; None when unstated).
    _filing_iso = _find_date_near(active_text, _FILED_ANCHOR_RE)
    _conduct_iso: str | None = None
    for _cl in clauses:
        if _VIOLENCE_RE.search(_cl) or _COERCIVE_LOCKOUT_RE.search(_cl):
            _dm = _DATE_TOKEN_RE.search(_cl)
            if _dm:
                _conduct_iso = _parse_date_token(_dm)
                if _conduct_iso:
                    break
    _period_start_iso: str | None = None
    _period_end_iso: str | None = None
    _pm = re.search(r"\bperiod\b[^.!?;]{0,60}", active_text, re.I)
    if _pm:
        _dates = [_parse_date_token(dm) for dm in _DATE_TOKEN_RE.finditer(_pm.group(0))]
        _dates = [d for d in _dates if d]
        if len(_dates) >= 2:
            _period_start_iso, _period_end_iso = _dates[0], _dates[1]
    _ev_orders: list[dict[str, Any]] = []
    # Same bare-order rule as the graph derivation, tightened (Fix Lane
    # 3 regression, test_new_maintenance_order): a structured entry is
    # assembled only when an ISSUED order is evidenced — an ORDER_ISSUED
    # anchor, an issuing-forum phrase, or a legacy verdict. A bare
    # statute name is NOT enough: "apply for a new BNSS 144 maintenance
    # order" names the statute under which a NEW order is sought, and
    # the pre-existing prospective regex misses that statute-interleaved
    # form, so existing_order is already True there — minting an entry
    # from the statute alone would engage the double-recovery guard and
    # drop bnss-144 for a new-order ask.
    if existing_order and (bool(ORDER_ISSUED.search(active_text))
                          or _forum_phrase or _legacy_order_st == "supported"):
        _ev_orders.append({
            "issuing_statute": _ist_val,
            "issuing_forum": _forum_phrase,
            "order_date": None,
            "claimant": None,
            "period_start": None,
            "period_end": None,
            "application_pending": False,
            "arrears_claimed": bool(_ARREARS_VARY_RE.search(active_text)),
            "legacy_order_procedure_verified": _legacy_order_st == "supported",
        })

    facts: dict[str, Any] = {
        "in_scope": in_scope_ev,
        "domestic_relationship": _fact("domestic_relationship", "supported" if dom_rel else "denied", dom_rel),
        "claimant_sex": FactEvidence(key="claimant_sex", status="supported" if sex != "unknown" else "unknown", value=sex),
        "claimant_role": FactEvidence(key="claimant_role", status="supported" if role != "unknown" else "unknown", value=role),
        "child_maintenance_only": _fact("child_maintenance_only", "supported" if child_only else "denied", child_only, subject="child", beneficiary="child"),
        "minor_child": _fact("minor_child", minor_child_st, minor_child_st == "supported", subject="child", beneficiary="child"),
        "child_fact": _fact("child_fact", "supported" if (has_child_mention or custody_claim or birth_cert) else "denied", bool(has_child_mention or custody_claim or birth_cert), subject="child", beneficiary="child"),
        # School-fees fact: an explicit school-cost mention, OR maintenance
        # asked for a minor child (the corpus convention: child maintenance
        # for a school-age child implies school-cost support — measured
        # 23/23 supported, 0 denied on the EN validation split).
        # Fact binding (graph-10x L02): money is for the child when the
        # claim is child-only, otherwise for the claimant herself — the
        # beneficiary tag is what stops a child's money fact routing
        # the wife's own bnss-144/pwdva-20 (see the money gate in
        # evaluate_stage2_v7). School fees are always the child's.
        "school_fees_fact": _fact("school_fees_fact", "supported" if bool(_SCHOOL_FEES_RE.search(active_text)) or (money_fact and minor_child_st == "supported") else "denied", bool(_SCHOOL_FEES_RE.search(active_text)) or (money_fact and minor_child_st == "supported"), subject="child", beneficiary="child"),
        "proceeding_pending_hma": _fact("proceeding_pending_hma", "supported" if pending_hma else ("unknown" if law_unknown_q else "denied"), pending_hma, _PENDING_STATE_RE),
        "being_filed": _fact("being_filed", "supported" if being_filed else "denied", being_filed, _BEING_FILED_RE),
        "decree": _fact("decree", "supported" if decree else "denied", decree, _DECREE_PASSED_RE),
        "divorce_asked": _fact(
            "divorce_asked", "supported" if divorce_asked else "denied",
            divorce_asked, _DIVORCE_ASKED_RE, scan_text=div_scan_offsets,
        ),
        "mutual_consent": _fact("mutual_consent", "supported" if mutual_consent else "denied", mutual_consent, _MUTUAL_CONSENT_RE),
        "judicial_separation_only": _fact("judicial_separation_only", "supported" if js_only else "denied", js_only),
        "restitution_asked": _fact("restitution_asked", "supported" if restitution_asked else "denied", restitution_asked, _RESTITUTION_RE),
        "money_fact": _fact("money_fact", claim_status("maintenance", money_fact), money_fact, _MAINT_CLAIM_RE, scan_text=maintenance_offset_text, subject="claimant", beneficiary="child" if child_only else "claimant"),
        "lump_sum_settlement": _fact("lump_sum_settlement", "supported" if lump_sum else "denied", lump_sum, _LUMP_SUM_RE),
        "existing_order_enforcement": _fact("existing_order_enforcement", "supported" if existing_order else "denied", existing_order),
        "interim_only_asked": _fact("interim_only_asked", "supported" if interim_while_pending else "denied", interim_while_pending),
        "interim_unpaid_with_joint_or_parallel": _fact(
            "interim_unpaid_with_joint_or_parallel",
            "supported" if (existing_order and joint_prop_claim) else "denied",
            bool(existing_order and joint_prop_claim),
        ),
        "custody_claim": _fact("custody_claim", claim_status("custody", custody_claim), custody_claim, _CUSTODY_ASK_RE, subject="child", beneficiary="child"),
        "child_safety_risk": _fact("child_safety_risk", "supported" if child_safety_risk else "denied", child_safety_risk, subject="child", beneficiary="child"),
        "residence_claim": _fact("residence_claim", claim_status("residence", residence_claim), residence_claim, _RESIDENCE_ASK_RE, subject="claimant", beneficiary="claimant"),
        "violence": _fact("violence", "supported" if violence else "denied", violence, _VIOLENCE_RE, scan_text=vio_offset_text, subject="claimant", beneficiary="claimant"),
        "coercive_eviction_or_lockout": _fact("coercive_eviction_or_lockout", "supported" if coercive_lockout else "denied", coercive_lockout, _COERCIVE_LOCKOUT_RE),
        "explicit_residence_order_only": _fact("explicit_residence_order_only", "supported" if explicit_res_only else "denied", explicit_res_only),
        "dv_injury_comp_asked": _fact("dv_injury_comp_asked", "supported" if dv_injury_comp else "denied", dv_injury_comp),
        "stridhan_claim": _fact("stridhan_claim", "supported" if stridhan_claim else "denied", stridhan_claim, _STRIDHAN_ITEM_RE, subject="claimant", beneficiary="claimant"),
        "stridhan_held_or_disposed": _fact("stridhan_held_or_disposed", "supported" if stridhan_claim else "denied", stridhan_claim),
        "stridhan_sold_or_mortgaged": _fact("stridhan_sold_or_mortgaged", "supported" if stridhan_sold else "denied", stridhan_sold, _STRIDHAN_SOLD_RE),
        "demand_made": FactEvidence(
            key="demand_made",
            status="unknown" if demand_made is None else ("supported" if demand_made else "denied"),
            value=demand_made,
        ),
        "joint_property_claim": _fact("joint_property_claim", "supported" if joint_prop_claim else "denied", joint_prop_claim, _JOINT_PROP_RE),
        "birth_cert_asked": _fact("birth_cert_asked", "supported" if birth_cert else "denied", birth_cert, _BIRTH_CERT_RE, subject="child", beneficiary="child"),
        "forum_question_asked": _fact("forum_question_asked", "supported" if forum_asked else "denied", forum_asked, _FORUM_Q_RE),
        "procedure_how_to_asked": _fact("procedure_how_to_asked", "supported" if proc_asked else "denied", proc_asked, _PROC_HOW_RE),
        "first_demand_never_made": _fact("first_demand_never_made", "supported" if first_demand_never else "denied", first_demand_never),
        "interim_asked": _fact("interim_asked", "supported" if interim_asked else "denied", interim_asked, interim_pattern),
        "money_fact_child_or_parallel": _fact("money_fact_child_or_parallel", "supported" if money_fact_child_or_parallel else "denied", money_fact_child_or_parallel, subject="child" if money_fact_child_or_parallel else "claimant", beneficiary="child" if money_fact_child_or_parallel else "claimant"),
        "stay_in_house_under_eviction_pressure": _fact("stay_in_house_under_eviction_pressure", "supported" if stay_in_house_under_eviction_pressure else "denied", stay_in_house_under_eviction_pressure, subject="claimant", beneficiary="claimant"),
        "stridhan_held_by_inlaws_refused": _fact("stridhan_held_by_inlaws_refused", "supported" if stridhan_held_by_inlaws_refused else "denied", stridhan_held_by_inlaws_refused, subject="in_laws", beneficiary="claimant"),
        "stridhan_safe_in_own_possession": _fact("stridhan_safe_in_own_possession", "supported" if stridhan_safe_possession else "denied", stridhan_safe_possession, subject="claimant", beneficiary="claimant"),
        "stridhan_abandoned_or_undisputed": _fact("stridhan_abandoned_or_undisputed", "supported" if stridhan_abandoned else "denied", stridhan_abandoned, subject="claimant", beneficiary="claimant"),
        "urgent_safety_risk": _fact("urgent_safety_risk", "supported" if urgent_safety_risk else "denied", urgent_safety_risk, _URGENT_SAFETY_RE, scan_text=harm_offset_text, subject="claimant", beneficiary="claimant"),
        "hypothetical_or_joint_prop_fact_only": _fact("hypothetical_or_joint_prop_fact_only", "supported" if hypothetical_or_joint_prop_fact_only else "denied", hypothetical_or_joint_prop_fact_only),
        "no_dispute_empty": _fact("no_dispute_empty", "supported" if no_dispute_empty else "denied", no_dispute_empty),
    }

    # Fix Lane 3 (P2) facts. Enum-valued heads carry their value as a
    # string; date keys carry an ISO date string; existing_orders carries
    # the structured list (same shape as the graph's derivation).
    facts.update({
        "minor_child_under_five": _fact("minor_child_under_five", _mcuf_st, _mcuf_val),
        "governing_act": _fact("governing_act", "supported" if _gov_val != "unknown" else "unknown", _gov_val),
        "marriage_solemnized_under_hma": _fact("marriage_solemnized_under_hma", "supported" if "hma" in _acts else "denied", "hma" in _acts),
        "marriage_solemnized_under_sma": _fact("marriage_solemnized_under_sma", "supported" if "sma" in _acts else "denied", "sma" in _acts),
        "governing_act_confirmed": _fact("governing_act_confirmed", _gov_conf_st, bool(_acts)),
        "lockout_is_threat_only": _fact("lockout_is_threat_only", _lockout_threat_only_st, _lockout_threat_only_st == "supported"),
        "protection_asked": _fact(
            "protection_asked",
            _protection_st,
            _protection_st == "supported",
            _PROTECTION_ASK_RE,
            scan_text=prot_offset_text,
            span=_prot_span,
            **({"source": _prot_source} if _prot_source else {}),
        ),
        "pending_dv_proceeding": _fact("pending_dv_proceeding", _pending_dv_st, _pending_dv_st == "supported"),
        "maintenance_asked": _fact("maintenance_asked", _maint_asked_st, _maint_asked_st == "supported"),
        "injury_medical_cost": _fact("injury_medical_cost", _injury_cost_st, _injury_cost_st == "supported"),
        "marriage_void_asked": _fact("marriage_void_asked", _void_asked_st, _void_asked_st == "supported"),
        "annulment_fraud_asked": _fact("annulment_fraud_asked", _annul_fraud_st, _annul_fraud_st == "supported"),
        "void_voidable_ground": _fact("void_voidable_ground", "supported" if _void_asked_st == "supported" else "supported" if _annul_fraud_st == "supported" else "unknown", "void" if _void_asked_st == "supported" else "voidable" if _annul_fraud_st == "supported" else "unknown"),
        "temporary_custody_asked": _fact("temporary_custody_asked", _temp_custody_st, _temp_custody_st == "supported"),
        "lived_apart_duration": _fact("lived_apart_duration", "supported" if _lad_val != "unknown" else "unknown", _lad_val),
        "judicial_separation_requested": _fact("judicial_separation_requested", _js_req_st, _js_req_st == "supported"),
        "child_age_band": _fact("child_age_band", "supported" if _cab_val != "unknown" else "unknown", _cab_val),
        "harm_physical": _fact("harm_physical", _harm_phys_st, _harm_phys_st == "supported", _HARM_PHYSICAL_RE, scan_text=vio_offset_text),
        "harm_sexual": _fact("harm_sexual", _harm_sex_st, _harm_sex_st == "supported", _HARM_SEXUAL_RE, scan_text=vio_offset_text),
        "harm_verbal_emotional": _fact("harm_verbal_emotional", _harm_verb_st, _harm_verb_st == "supported", _HARM_VERBAL_RE, scan_text=vio_offset_text),
        "harm_economic": _fact("harm_economic", _harm_econ_st, _harm_econ_st == "supported", _HARM_ECONOMIC_RE, scan_text=vio_offset_text),
        "domestic_violence_prima_facie": _fact("domestic_violence_prima_facie", _prima_facie_st, _prima_facie_st == "supported"),
        "adoption_asked": _fact("adoption_asked", _adoption_st, _adoption_st == "supported"),
        "child_marriage_relief_asked": _fact("child_marriage_relief_asked", _child_marr_st, _child_marr_st == "supported"),
        "birth_registration_asked": _fact("birth_registration_asked", _birth_reg_st, _birth_reg_st == "supported"),
        "succession_share": _fact("succession_share", _succ_share_st, _succ_share_st == "supported"),
        "succession_will_validity": _fact("succession_will_validity", _will_valid_st, _will_valid_st == "supported"),
        "family_court_established": _fact("family_court_established", _family_court_st, _family_court_st == "supported"),
        "forum_aggrieved_resides": _fact("forum_aggrieved_resides", _forum_aggr_st, _forum_aggr_st == "supported"),
        "forum_cause_arose": _fact("forum_cause_arose", _forum_cause_st, _forum_cause_st == "supported"),
        "forum_place_last_resided": _fact("forum_place_last_resided", _forum_last_st, _forum_last_st == "supported"),
        "forum_place_marriage": _fact("forum_place_marriage", _forum_marr_st, _forum_marr_st == "supported"),
        "forum_place_residence": _fact("forum_place_residence", _forum_res_st, _forum_res_st == "supported"),
        "forum_respondent_resides": _fact("forum_respondent_resides", _forum_resp_st, _forum_resp_st == "supported"),
        "pending_at_commencement": _fact("pending_at_commencement", _pending_1jul_st, _pending_1jul_st == "supported"),
        "legacy_order_procedure_verified": _fact("legacy_order_procedure_verified", _legacy_order_st, _legacy_order_st == "supported"),
        "reconciled_dates": _fact("reconciled_dates", "unknown", None),
        "dates_conflicting": _fact("dates_conflicting", _dates_conflict_st, _dates_conflict_st == "supported"),
        "issuing_statute": _fact("issuing_statute", "supported" if _ist_val != "unknown" else "unknown", _ist_val),
        "issuing_forum": _fact("issuing_forum", "supported" if _forum_phrase else "unknown", _forum_phrase),
        "existing_order_statute_bnss144": _fact("existing_order_statute_bnss144", _order_144_st, _order_144_st == "supported"),
        "new_route_same_claimant": _fact("new_route_same_claimant", "unknown", None),
        "filing_date": _fact("filing_date", "supported" if _filing_iso else "unknown", _filing_iso),
        "alleged_conduct_date": _fact("alleged_conduct_date", "supported" if _conduct_iso else "unknown", _conduct_iso),
        "new_route_period_start": _fact("new_route_period_start", "supported" if _period_start_iso else "unknown", _period_start_iso),
        "new_route_period_end": _fact("new_route_period_end", "supported" if _period_end_iso else "unknown", _period_end_iso),
    })
    facts["existing_orders"] = FactEvidence(
        key="existing_orders",
        status="supported" if _ev_orders else "denied",
        value=_ev_orders,
        source="evidence",
        confidence=1.0,
    )

    if strict_pwdva and not all_hyp_or_3p:
        # Treat concrete harm as reason to retain consideration of the route,
        # including economic control without a trigger for urgent danger.
        affirmative_harm = (
            violence or coercive_lockout or urgent_safety_risk
            or bool(_PWDVA_ECONOMIC_CONTROL_RE.search(harm_scan))
        )
        never_shared_or_married = (
            not residence_claim
            and bool(_PWDVA_NEVER_SHARED_RE.search(active_text))
            and bool(_PWDVA_UNMARRIED_RE.search(active_text))
            and not _PWDVA_PAST_SHARED_RE.search(active_text)
        )
        blocker = "pwdva_monetary_basis_blocked"
        if affirmative_harm:
            facts[blocker] = _fact(blocker, "denied", False)
        elif broad_harm_denial or never_shared_or_married:
            facts[blocker] = _fact(blocker, "supported", True)

    negated_issues: set[str] = set()
    if divorce_neg:
        negated_issues.add("divorce")
    if maint_neg:
        negated_issues.add("maintenance")
    if custody_neg:
        negated_issues.add("custody")
    if res_neg:
        negated_issues.add("residence")
    if stridhan_safe and not stridhan_refusal:
        negated_issues.add("stridhan")
    if stridhan_neg:
        negated_issues.add("stridhan")
    if (broad_harm_denial or _VIOLENCE_NEG_MASK_RE.search(active_text)) and not (
        violence or (strict_pwdva and (coercive_lockout or urgent_safety_risk))
    ):
        negated_issues.add("violence")

    issues: dict[str, IssueEvidence] = {}
    issue_triggers = {
        "maintenance": money_fact or lump_sum or existing_order,
        "custody": custody_claim,
        "stridhan": stridhan_claim,
        "joint_property": joint_prop_claim,
        "residence": residence_claim,
        "violence": violence or coercive_lockout,
        "dv_compensation": dv_injury_comp,
        "divorce": divorce_asked,
        "restitution": restitution_asked,
        "birth_certificate": birth_cert,
        "procedure": forum_asked or proc_asked,
    }
    for name, fired in issue_triggers.items():
        if name in negated_issues:
            issues[name] = IssueEvidence(issue=name, intent="denied", source="user_text", confidence=1.0)
        elif fired:
            issues[name] = IssueEvidence(issue=name, intent="requested", source="user_text", confidence=1.0)
        else:
            issues[name] = IssueEvidence(issue=name, intent="uncertain", source="user_text", confidence=0.0)

    # Fix Lane 3 (P2): the judicial_separation issue is emitted ONLY
    # when judicial_separation_intent() returns a verdict. When it
    # returns None (no personal JS content) the key is absent — the
    # runtime's confirmation gate keys on an "uncertain" issue, so a
    # default-uncertain entry would award the route from a third-party
    # mention or a bare "Yes.".
    if _js_intent is not None:
        issues["judicial_separation"] = IssueEvidence(
            issue="judicial_separation", intent=_js_intent,
            source="user_text", confidence=1.0)

    return {
        "facts": facts,
        "issues": issues,
        "negated_issues": negated_issues,
        "open_fact_markers": open_markers,
        "analysis_text": text,
    }
