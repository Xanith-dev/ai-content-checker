"""Shared fixtures: representative AI-like and human-like samples."""

import pytest

# Formal, uniform, transition-heavy, AI-favored vocab, no contractions.
AI_LIKE = """
In today's world, it is important to note that technology plays a pivotal role
in shaping modern society. Moreover, the multifaceted nature of innovation
underscores the crucial importance of a holistic approach. Furthermore,
organizations must leverage robust frameworks to navigate the intricate
landscape of digital transformation. Additionally, stakeholders should foster
a culture that empowers individuals to embark on meaningful initiatives.

In today's world, businesses must streamline their operations to remain
competitive. Moreover, the seamless integration of cutting-edge tools enables
companies to unlock unprecedented value. Furthermore, leaders must cultivate
an environment that bolsters collaboration and elevates productivity.
Additionally, a nuanced understanding of market dynamics is paramount.

In conclusion, the realm of technology offers a vibrant tapestry of
opportunities. Moreover, embracing innovation is a testament to forward
thinking. Furthermore, the meticulous execution of strategy remains pivotal.
Additionally, organizations that harness these principles will thrive.
""".strip()

# Bursty, contractions, first person, hedging, varied sentence/paragraph length.
HUMAN_LIKE = """
I tried the new espresso place down the road yesterday. Honestly? It was kind
of a mess. The barista couldn't find the oat milk, dropped a spoon, laughed it
off, and then made me what might be the best flat white I've had in years.

Weird how that works.

My friend Dana reckons the secret is the water - she's probably right, she
usually is about this stuff. Me, I think it's just that they actually care.
You can taste it, you know? When someone gives a damn.

Anyway. I'll go back. Maybe tomorrow, maybe not. Depends if the rain holds off
and whether I can drag myself out of bed before the queue gets silly.
""".strip()


@pytest.fixture
def ai_like():
    return AI_LIKE


@pytest.fixture
def human_like():
    return HUMAN_LIKE
