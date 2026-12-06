"""Country mathematics standards, age-group profiles, and cross-country 'Butter on Top' innovations."""

from __future__ import annotations

from typing import Any

COUNTRY_PROFILES: dict[str, dict[str, Any]] = {
    "United States": {
        "framework": "CCSS-M (Common Core State Standards for Mathematics) & NCTM Mathematical Practices",
        "nativeStrength": "Focus on Standards for Mathematical Practice (MP1–MP8) and conceptual fluency.",
        "standardCodesByAge": {
            "5-7": "CCSS.MATH.CONTENT.1.OA / 2.NBT (Operations & Algebraic Thinking, Place Value)",
            "8-9": "CCSS.MATH.CONTENT.3.NF / 4.OA (Fractions as Numbers, Multi-Step Word Problems)",
            "10-11": "CCSS.MATH.CONTENT.5.NF / 6.RP (Fraction Operations, Ratios & Proportional Reasoning)",
            "12-13": "CCSS.MATH.CONTENT.7.RP / 8.EE (Proportional Relationships, Linear Equations & Functions)",
            "14-16": "CCSS.MATH.CONTENT.HSA / HSF / HSS (Algebraic Modeling, Functions & Statistical Inference)",
        },
        "butterBorrowKey": "singapore_bar_and_japanese_neriage",
    },
    "United Kingdom": {
        "framework": "DfE National Curriculum for Mathematics & NCETM Teaching for Mastery",
        "nativeStrength": "Coherent small-step progression, variation theory, and fluency-reasoning-problem solving.",
        "standardCodesByAge": {
            "5-7": "UK Key Stage 1 (Years 1–2): Number, Place Value & Concrete Fractions",
            "8-9": "UK Lower Key Stage 2 (Years 3–4): Multiplicative Reasoning & Equivalent Fractions",
            "10-11": "UK Upper Key Stage 2 (Years 5–6): Ratio, Percentage & Algebraic Generalisation",
            "12-13": "UK Key Stage 3 (Years 7–8): Proportional Change, Linear Graphs & Geometric Proof",
            "14-16": "UK Key Stage 4 / GCSE Higher-Foundation: Functional Modeling, Quadratics & Probability",
        },
        "butterBorrowKey": "dutch_rme_and_finnish_phenomenon",
    },
    "India": {
        "framework": "NCERT / CBSE & NEP 2020 Experiential Competency-Based Mathematics",
        "nativeStrength": "Strong arithmetic fluency, mental math agility, and structured procedural mastery.",
        "standardCodesByAge": {
            "5-7": "NEP 2020 Foundational Stage (Classes 1–2): Play-Based Number Sense & Patterns",
            "8-9": "NEP Preparatory Stage (Classes 3–4): Visual Fractions, Measurement & Everyday Money Math",
            "10-11": "NEP Preparatory/Middle (Classes 5–6): Fractions, Ratios, Integers & Spatial Symmetry",
            "12-13": "NCERT Middle Stage (Classes 7–8): Algebraic Identities, Linear Equations & Data Handling",
            "14-16": "NCERT Secondary Stage (Classes 9–10): Coordinate Modeling, Trigonometry & Real-World Statistics",
        },
        "butterBorrowKey": "singapore_bar_and_japanese_neriage",
    },
    "Singapore": {
        "framework": "Singapore MOE Mathematics Curriculum (Pentagonal Problem-Solving Framework)",
        "nativeStrength": "Concrete-Pictorial-Abstract (CPA) progression and Bar Model Method heuristics.",
        "standardCodesByAge": {
            "5-7": "MOE Primary 1–2: Whole Numbers, Number Bonds & Early Model Drawing",
            "8-9": "MOE Primary 3–4: Fraction Models, Area/Perimeter & Bar Heuristics",
            "10-11": "MOE Primary 5–6 (PSLE Track): Ratio, Percentage, Speed & Multi-Step Heuristics",
            "12-13": "MOE Secondary 1–2: Algebraic Manipulation, Direct/Inverse Proportion & Congruence",
            "14-16": "MOE Secondary 3–4 (O-Level): Functions, Optimization, Vectors & Statistical Reasoning",
        },
        "butterBorrowKey": "dutch_rme_and_finnish_phenomenon",
    },
    "Australia": {
        "framework": "ACARA Australian Curriculum v9.0 — Mathematics (Understanding, Fluency, Problem-Solving, Reasoning)",
        "nativeStrength": "Four proficiency strands integrated with real-world numeracy across contexts.",
        "standardCodesByAge": {
            "5-7": "AC9M1 / AC9M2: Number Partitioning, Patterning & Informal Measurement",
            "8-9": "AC9M3 / AC9M4: Multiplicative Thinking, Unit Fractions & Data Displays",
            "10-11": "AC9M5 / AC9M6: Proportional Reasoning, Decimals/Percentages & Cartesian Intro",
            "12-13": "AC9M7 / AC9M8: Linear Relationships, Algebraic Equivalence & Probability Experiments",
            "14-16": "AC9M9 / AC9M10: Non-Linear Modeling, Geometric Proof & Statistical Critique",
        },
        "butterBorrowKey": "japanese_bansho_and_estonian_algo",
    },
    "Canada": {
        "framework": "Ontario / WNCP Mathematics Curriculum (Social-Emotional Learning & Mathematical Modeling)",
        "nativeStrength": "Explicit coding/computational thinking strands and financial literacy integration.",
        "standardCodesByAge": {
            "5-7": "Ontario Grade 1–2 (Strands B–F): Number Sense, Coding Sequential Events & Spatial Reasoning",
            "8-9": "Ontario Grade 3–4: Fractions, Repeating/Growing Code Loops & Financial Decisions",
            "10-11": "Ontario Grade 5–6: Ratios, Rates, Conditional Coding & Data Literacy",
            "12-13": "Ontario Grade 7–8: Linear Relations, Subprograms in Math & Proportional Modeling",
            "14-16": "Ontario Grade 9–10 (De-streamed MTH1W): Algebraic Modeling, Data Science & Financial Growth",
        },
        "butterBorrowKey": "singapore_bar_and_japanese_neriage",
    },
    "Finland": {
        "framework": "Finnish National Core Curriculum (OPS) — Phenomenon-Based & Transversal Competence",
        "nativeStrength": "Low-stress inquiry, interdisciplinary phenomenon modeling, and learner autonomy.",
        "standardCodesByAge": {
            "5-7": "Finnish Grades 1–2: Playful Number Exploration, Logic Games & Spatial Classification",
            "8-9": "Finnish Grades 3–4: Mental Strategies, Fractions in Nature & Estimation Sense",
            "10-11": "Finnish Grades 5–6: Proportional Phenomena, Algorithmic Thinking & Statistical Inquiry",
            "12-13": "Finnish Grades 7–8: Algebraic Modeling, Functions in Society & Geometric Constructions",
            "14-16": "Finnish Grade 9 / Lukio Bridge: Applied Modeling, Optimization & Decision Mathematics",
        },
        "butterBorrowKey": "russian_invariant_and_japanese_bansho",
    },
    "UAE / International (IB)": {
        "framework": "UAE MOE / IB PYP-MYP Mathematics (Inquiry-Driven Conceptual Understanding)",
        "nativeStrength": "Global contexts, transdisciplinary inquiry, and criterion-based assessment (Criteria A–D).",
        "standardCodesByAge": {
            "5-7": "IB PYP Early/Lower Primary: Patterning, Base-10 Exploration & Measurement Inquiry",
            "8-9": "IB PYP Upper Primary: Fractional Equivalence, Data Representation & Shape Systems",
            "10-11": "IB MYP Year 1 (Criteria A–D): Proportional Systems, Algebraic Expressions & Real-Life Math",
            "12-13": "IB MYP Years 2–3: Linear Modeling, Geometric Relationships & Statistical Investigation",
            "14-16": "IB MYP Years 4–5: Functional Transformations, Proof & Criterion D Global Modeling",
        },
        "butterBorrowKey": "singapore_bar_and_estonian_algo",
    },
}

CROSS_COUNTRY_INNOVATIONS: dict[str, dict[str, str]] = {
    "singapore_bar_and_japanese_neriage": {
        "title": "Singaporean 'Before-and-After' Bar Modeling + Japanese 'Neriage' (Collaborative Synthesis)",
        "originCountries": "Singapore & Japan",
        "whyMissingLocally": "Most curricula jump straight from word problems to symbolic algebra or rote formulas without a unified visual invariant diagram or structured student-solution comparison.",
        "credibilityImpact": "Transforms word-problem anxiety into visual certainty; teachers see multiple student strategies compared side-by-side on a 'Bansho' board, visibly raising instructional rigor.",
    },
    "dutch_rme_and_finnish_phenomenon": {
        "title": "Dutch Realistic Mathematics Education (Guided Reinvention) + Finnish Phenomenon Modeling",
        "originCountries": "Netherlands & Finland",
        "whyMissingLocally": "Standard mastery tracks often isolate math procedures from messy, multi-disciplinary real-world phenomena where students must invent the model themselves.",
        "credibilityImpact": "Demonstrates 2-year future readiness: students practice mathematical modeling of real civic/tech/environmental data rather than pre-packaged textbook exercises.",
    },
    "japanese_bansho_and_estonian_algo": {
        "title": "Japanese 'Bansho' Visual Board Memory + Estonian Algorithmic Estimation Sanity-Checks",
        "originCountries": "Japan & Estonia",
        "whyMissingLocally": "Traditional classrooms erase worked steps mid-lesson and rarely teach students to verify digital/AI outputs via rapid order-of-magnitude sanity bounds.",
        "credibilityImpact": "Positions the curriculum at the frontier of AI-era numeracy—learners validate machine calculations with human estimation bounds.",
    },
    "russian_invariant_and_japanese_bansho": {
        "title": "Eastern European 'Invariant & Parity' Micro-Puzzles + Japanese 'Bansho' Board Progression",
        "originCountries": "Eastern European Math Circles & Japan",
        "whyMissingLocally": "Standard school math focuses on finding a single answer rather than asking 'what stays unchanged when everything else transforms?'",
        "credibilityImpact": "Builds deep mathematical proof intuition and delights curious learners with 'magic-trick' invariants that reviewers immediately recognize as elite enrichment.",
    },
}

AGE_GROUP_PROFILES: dict[str, dict[str, Any]] = {
    "5-7": {
        "label": "Ages 5–7 (Early Primary / Grades 1–2)",
        "chunkMinutes": 8,
        "enjoymentTheme": "Storybook Mystery & Tactile Toy/Snack Lab",
        "cognitiveGuard": "Max 2-step oral instructions; concrete physical objects before symbols.",
    },
    "8-9": {
        "label": "Ages 8–9 (Upper Primary / Grades 3–4)",
        "chunkMinutes": 10,
        "enjoymentTheme": "Detective Quest & Mini-Builder Challenge",
        "cognitiveGuard": "Pair pictorial bar/area models with spoken reasoning frames.",
    },
    "10-11": {
        "label": "Ages 10–11 (Intermediate / Grades 5–6)",
        "chunkMinutes": 12,
        "enjoymentTheme": "Game-Design Studio & Real-Life Budget Mission",
        "cognitiveGuard": "Bridge visual models to early symbolic expressions; prevent rote trick shortcuts.",
    },
    "12-13": {
        "label": "Ages 12–13 (Middle School / Grades 7–8)",
        "chunkMinutes": 14,
        "enjoymentTheme": "AI-Check Challenge, Sports/Gaming Analytics & Escape Puzzle",
        "cognitiveGuard": "Connect algebraic notation directly to tables, graphs, and real decision tradeoffs.",
    },
    "14-16": {
        "label": "Ages 14–16 (High School / Grades 9–10)",
        "chunkMinutes": 15,
        "enjoymentTheme": "Startup Optimization Lab & Real-World Data Audit",
        "cognitiveGuard": "Balance symbolic rigor with modeling assumptions, edge cases, and verification.",
    },
}

UNCONVENTIONAL_REVIEWER_GEMS: list[dict[str, str]] = [
    {
        "name": "Productive Failure Pre-Lesson Challenge (Manu Kapur Research)",
        "description": "Students attempt a rich, slightly-beyond-reach challenge for 8 minutes BEFORE being taught the formula. Struggling to invent representations primes neural schema so the subsequent teacher explanation clicks 2x deeper.",
        "justification": "Meta-analyses show Productive Failure outperforms 'tell-and-practice' on conceptual transfer and delayed post-tests without sacrificing procedural fluency.",
    },
    {
        "name": "'Spot-the-AI-Hallucination' Metacognitive Audit",
        "description": "Instead of solving 10 identical problems, students inspect a plausible-looking 'AI Tutor' solution containing 1 subtle conceptual flaw (e.g., wrong unit, base-rate fallacy, or illegal cancellation) and write a 2-sentence correction.",
        "justification": "Future-proofs learners for 2026–2028 AI workflows where verifying automated reasoning is more valuable than mechanical calculation alone.",
    },
    {
        "name": "Goal-Free & Backward-Faded Worked Examples (Sweller Cognitive Load Theory)",
        "description": "Present a rich scenario without a specific question first ('What 3 math facts can you deduce here?'), then gradually fade steps in worked examples rather than jumping from full example to blank problem.",
        "justification": "Reduces extraneous means-end cognitive overload and surfaces authentic student curiosity before formal assessment.",
    },
    {
        "name": "Estimation-Before-Calculation 'Confidence Bet'",
        "description": "Before computing any exact answer, learners lock in a quick sanity range (low–high bound) and earn bonus team points when their final answer lands inside their predicted bound.",
        "justification": "Eliminates blind calculator/algorithm trust and turns number sense into a playful, zero-anxiety game.",
    },
]
