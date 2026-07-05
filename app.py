import re
import streamlit as st

st.set_page_config(page_title="Email Risk & Tone Rewriter", page_icon="✉️", layout="centered")

st.title("✉️ Email Risk & Tone Rewriter")
st.caption("Evaluate escalation risk in outgoing drafts and rewrite safely.")

st.markdown(
    """
**What this app returns**
- **Risk level**
- **Risky phrases**
- **Safer rewrite (same intent)**
- **Optional assertive vs diplomatic versions**

**Rules enforced**
- Preserve factual meaning  
- Remove inflammatory or ambiguous legal language  
- Keep concise and professional
"""
)

# Heuristic phrase library
RISK_PATTERNS = [
    (r"\b(unacceptable|ridiculous|absurd|outrageous)\b", "Inflammatory adjective"),
    (r"\b(immediately|right now|asap)\b", "Urgent command wording"),
    (r"\b(failure|failed|you failed)\b", "Blaming language"),
    (r"\b(your fault|to blame)\b", "Direct blame"),
    (r"\b(final warning|last warning)\b", "Escalatory threat"),
    (r"\b(legal action|lawsuit|sue|attorney|breach)\b", "Potentially legalistic/escalatory wording"),
    (r"\b(we demand|you must)\b", "Hard command phrasing"),
    (r"\b(never|always)\b", "Absolute/generalized wording"),
    (r"\b(completely unacceptable)\b", "Escalatory phrase"),
    (r"\b(if you don't|unless you)\b", "Conditional threat framing"),
]

SAFER_REPLACEMENTS = {
    "unacceptable": "concerning",
    "ridiculous": "not aligned with expectations",
    "absurd": "difficult to understand",
    "outrageous": "serious",
    "immediately": "as soon as possible",
    "right now": "promptly",
    "asap": "at your earliest convenience",
    "you failed": "this was not completed",
    "failure": "delay",
    "your fault": "the issue",
    "to blame": "responsible for this outcome",
    "final warning": "urgent request for resolution",
    "last warning": "urgent request",
    "legal action": "formal escalation",
    "lawsuit": "formal dispute",
    "sue": "pursue formal remedies",
    "attorney": "legal representative",
    "breach": "possible non-compliance",
    "we demand": "we request",
    "you must": "please",
    "never": "has not",
    "always": "frequently",
    "completely unacceptable": "not acceptable in its current form",
}

def find_risky_phrases(text: str):
    hits = []
    lowered = text.lower()
    for pattern, reason in RISK_PATTERNS:
        for m in re.finditer(pattern, lowered, flags=re.IGNORECASE):
            phrase = text[m.start():m.end()]
            hits.append((phrase, reason))
    # de-duplicate while preserving order
    seen = set()
    uniq = []
    for p, r in hits:
        key = (p.lower(), r)
        if key not in seen:
            seen.add(key)
            uniq.append((p, r))
    return uniq

def compute_risk_level(hit_count: int, text: str):
    exclamations = text.count("!")
    caps_words = len(re.findall(r"\b[A-Z]{3,}\b", text))
    score = hit_count * 2 + exclamations + min(caps_words, 3)

    if score <= 2:
        return "Low"
    if score <= 6:
        return "Medium"
    return "High"

def safer_rewrite(text: str):
    rewritten = text
    # phrase-level replacements (case-insensitive, word boundaries where suitable)
    # sort by length to replace longer phrases first
    for bad in sorted(SAFER_REPLACEMENTS.keys(), key=len, reverse=True):
        safe = SAFER_REPLACEMENTS[bad]
        rewritten = re.sub(
            rf"\b{re.escape(bad)}\b",
            safe,
            rewritten,
            flags=re.IGNORECASE
        )

    # Tone cleanup
    rewritten = re.sub(r"\s{2,}", " ", rewritten).strip()
    rewritten = rewritten.replace("!!", "!")
    rewritten = rewritten.replace("!.", ".")
    # Reduce excessive exclamation marks
    rewritten = re.sub(r"!{1,}", ".", rewritten)

    return rewritten

def optional_variants(text: str):
    base = safer_rewrite(text)

    assertive = (
        "Subject: Request for prompt resolution\n\n"
        f"{base}\n\n"
        "Please share a clear action plan and timeline by end of day."
    )

    diplomatic = (
        "Subject: Follow-up and next steps\n\n"
        f"{base}\n\n"
        "Could you please share the next steps and an expected timeline when convenient?"
    )

    return assertive, diplomatic

draft = st.text_area(
    "Paste outgoing email draft",
    height=220,
    placeholder="Example: This delay is completely unacceptable. If you don't resolve this immediately, we will take legal action."
)

col1, col2 = st.columns([1, 1])
with col1:
    analyze_btn = st.button("Analyze & Rewrite", type="primary")
with col2:
    show_variants = st.checkbox("Include assertive & diplomatic versions", value=True)

if analyze_btn:
    if not draft.strip():
        st.warning("Please paste an email draft first.")
    else:
        risky = find_risky_phrases(draft)
        risk_level = compute_risk_level(len(risky), draft)
        rewrite = safer_rewrite(draft)

        st.subheader("Results")

        st.markdown(f"**Risk level:** `{risk_level}`")

        st.markdown("**Risky phrases:**")
        if not risky:
            st.success("No obvious risky phrasing detected.")
        else:
            for phrase, reason in risky:
                st.write(f"- **{phrase}** — {reason}")

        st.markdown("**Safer rewrite (same intent):**")
        st.text_area("Safe version", value=rewrite, height=180)

        if show_variants:
            assertive, diplomatic = optional_variants(draft)
            st.markdown("**Optional versions:**")
            tab1, tab2 = st.tabs(["Assertive", "Diplomatic"])
            with tab1:
                st.text_area("Assertive version", value=assertive, height=220)
            with tab2:
                st.text_area("Diplomatic version", value=diplomatic, height=220)

st.markdown("---")
st.caption("Heuristic checker only (not legal advice). Review before sending.")