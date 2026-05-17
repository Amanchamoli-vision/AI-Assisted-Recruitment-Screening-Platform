# ai_parser.py — Resume analyzer for local Ollama models

import ollama
import re
from config import ROLES



def build_prompt(resume_text: str, role_key: str) -> str:
    role = ROLES[role_key]
    must_have = role["selection_criteria"]["must_have"]
    must_have_str = ", ".join(must_have)

    prompt = f"""Extract information from this resume and return ONLY the fields below. No extra text.

Full Name:
Email:
Phone:
Location:
Experience:
Education:
Skills:
Certifications:
Key Strengths:
Concerns:

RESUME:
{resume_text[:2000]}

Fill every field. Write "Not Mentioned" only if truly not found.
IMPORTANT: For Certifications — look carefully for any courses, certificates, online certifications
(NPTEL, Coursera, Udemy, Google, Microsoft, AWS, etc). Extract them all.
Role being evaluated: {role['display_name']}
Must-have keywords for this role: {must_have_str}"""

    return prompt


# ══════════════════════════════════════════════════════════════════
# CERTIFICATION EXTRACTOR — directly from resume text
# ══════════════════════════════════════════════════════════════════

def extract_certifications_from_resume(resume_text: str) -> str:
    cert_keywords = [
        "certified", "certification", "certificate", "certifications",
        "nptel", "coursera", "udemy", "linkedin learning",
        "google", "microsoft certified", "aws certified", "aws",
        "oracle certified", "cisco", "comptia", "isro",
        "internshala", "great learning", "simplilearn",
        "edx", "pluralsight", "infosys springboard",
        "hackerrank", "hackerearth", "codechef", "leetcode",
        "sololearn", "kaggle", "datacamp", "alison",
        "skillshare", "swayam", "spoken tutorial",
        "course completed", "online course", "training",
        "workshop", "bootcamp", "boot camp",
    ]

    lines = resume_text.split("\n")
    found_certs = []
    in_cert_section = False

    for line in lines:
        line_stripped = line.strip()
        line_lower    = line_stripped.lower()

        if not line_stripped:
            continue

        if re.match(
            r'^(certifications?|courses?|training|achievements?|'
            r'licenses?|awards?|workshops?)\s*:?\s*$',
            line_lower
        ):
            in_cert_section = True
            continue

        if in_cert_section and re.match(
            r'^(education|experience|skills?|projects?|work|employment|'
            r'objective|summary|references?|languages?|hobbies?|interests?)\s*:?\s*$',
            line_lower
        ):
            in_cert_section = False

        if in_cert_section and len(line_stripped) > 4:
            found_certs.append(line_stripped)
            continue

        if any(kw in line_lower for kw in cert_keywords):
            if len(line_stripped) > 5 and line_stripped not in found_certs:
                found_certs.append(line_stripped)

    if found_certs:
        unique_certs = list(dict.fromkeys(found_certs))[:8]
        return " | ".join(unique_certs)

    return "Not Mentioned"


# ══════════════════════════════════════════════════════════════════
# SCORE CALCULATOR — keyword + education based
# ══════════════════════════════════════════════════════════════════

def calculate_score_from_resume(resume_text: str, role_key: str) -> int:
    """
    Calculate match score from resume keywords.

    Scoring breakdown:
      must_have keywords  : 8 pts each   (max 40)
      good_to_have        : 5 pts each   (max 25)
      required_skills     : 3 pts each   (max 18)
      preferred_skills    : 2 pts each   (max 7)
      education match     : +10 bonus (sirf ek baar)
      must_have minimum   : kam se kam 2 must_have match
                            hone chahiye warna score 0
      ─────────────────────────────────────────────────
      Total max           : 100 (capped)

    NOTE: AI ka score bilkul ignore kiya jaata hai.
    Sirf yahi function final score decide karta hai.
    """
    role         = ROLES[role_key]
    resume_lower = resume_text.lower()

    must_have        = role["selection_criteria"]["must_have"]
    good_to_have     = role["selection_criteria"]["good_to_have"]
    required_skills  = role["required_skills"]
    preferred_skills = role["preferred_skills"]
    required_edu     = role["required_education"]

    # ── Must-have keywords match karo ────────────────────────────
    must_matched = [kw for kw in must_have if kw.lower() in resume_lower]

    # HARD GATE: agar must_have mein se 2 bhi match nahi hue
    # toh score 0 — clearly wrong role hai
    if len(must_matched) < 2:
        print(f"   GATE FAILED: only {len(must_matched)} must_have matched "
              f"(minimum 2 required) → score = 0")
        return 0

    score = 0

    # Must-have: 8 pts each (max 40)
    score += min(len(must_matched) * 8, 40)

    # Good-to-have: 5 pts each (max 25)
    good_matched = [kw for kw in good_to_have if kw.lower() in resume_lower]
    score += min(len(good_matched) * 5, 25)

    # Required skills: 3 pts each (max 18)
    req_matched = [s for s in required_skills if s.lower() in resume_lower]
    score += min(len(req_matched) * 3, 18)

    # Preferred skills: 2 pts each (max 7)
    pref_matched = [s for s in preferred_skills if s.lower() in resume_lower]
    score += min(len(pref_matched) * 2, 7)

    # Education bonus: +10 (sirf ek baar)
    edu_matched = False
    for edu in required_edu:
        if edu.lower() in resume_lower:
            score += 10
            edu_matched = True
            print(f"   Education bonus +10 ({edu})")
            break

    final = min(score, 100)

    print(f"   Score breakdown →"
          f" must:{len(must_matched)}×8={min(len(must_matched)*8,40)}"
          f" | good:{len(good_matched)}×5={min(len(good_matched)*5,25)}"
          f" | skills:{len(req_matched)}×3={min(len(req_matched)*3,18)}"
          f" | pref:{len(pref_matched)}×2={min(len(pref_matched)*2,7)}"
          f" | edu_bonus:{10 if edu_matched else 0}"
          f" | total:{final}")

    return final


# ══════════════════════════════════════════════════════════════════
# SELECTION / REJECTION REASON GENERATORS
# ══════════════════════════════════════════════════════════════════

def get_selection_reason(candidate_data: dict, role_key: str, score: int) -> str:
    role      = ROLES[role_key]
    role_name = role["display_name"]
    name      = candidate_data.get("full_name", "The candidate")
    strengths = candidate_data.get("key_strengths", "")
    education = candidate_data.get("education", "")
    experience= candidate_data.get("total_experience", "")
    certs     = candidate_data.get("certifications", "")

    parts = []
    parts.append(
        f"After a thorough evaluation of the submitted resume, {name} has demonstrated "
        f"a strong alignment with the requirements of the {role_name} position, achieving "
        f"a match score of {score}/100."
    )
    if strengths and strengths.lower() not in ["not mentioned", "n/a", ""]:
        parts.append(f"Notable strengths: {strengths.rstrip('.')}.")
    if education and education.lower() not in ["not mentioned", "n/a", ""]:
        edu_short = education[:120] + "..." if len(education) > 120 else education
        parts.append(f"Education: {edu_short}")
    if experience and experience.lower() not in ["not mentioned", "n/a", ""]:
        exp_short = experience[:120] + "..." if len(experience) > 120 else experience
        parts.append(f"Experience: {exp_short}")
    if certs and certs.lower() not in ["not mentioned", "n/a", ""]:
        cert_short = certs[:150] + "..." if len(certs) > 150 else certs
        parts.append(f"Certifications/Courses: {cert_short}")
    parts.append(
        "Based on the above assessment, the candidate has been shortlisted "
        "for the next stage of the recruitment process."
    )
    return " ".join(parts)


def get_rejection_reason(candidate_data: dict, role_key: str, score: int) -> str:
    role         = ROLES[role_key]
    role_name    = role["display_name"]
    resume_text  = candidate_data.get("raw_output", "")
    resume_lower = resume_text.lower()

    must_have    = role["selection_criteria"]["must_have"]
    must_missing = [kw for kw in must_have if kw.lower() not in resume_lower]

    required_skills = role["required_skills"]
    skills_missing  = [s for s in required_skills if s.lower() not in resume_lower]

    parts = []
    parts.append(
        f"Thank you for your interest in the {role_name} position. After a careful review "
        f"of your application, we regret to inform you that your profile did not meet the "
        f"minimum qualification criteria at this time, with a match score of {score}/100 "
        f"(minimum required: 60/100)."
    )
    if score < 20:
        parts.append(
            "The submitted resume reflects a significant gap between your current profile "
            "and the core competencies required for this role."
        )
    elif score < 40:
        parts.append(
            "While your profile shows some background, it does not sufficiently "
            "address the key requirements for this position."
        )
    else:
        parts.append(
            "Your profile demonstrates partial alignment with the role requirements; "
            "however, it falls short of the threshold needed to proceed to the next stage."
        )
    if must_missing:
        parts.append(
            f"Key competencies not clearly demonstrated: {', '.join(must_missing)}."
        )
    if skills_missing:
        parts.append(
            f"Required skills not evidenced: {', '.join(skills_missing[:4])}."
        )
    parts.append(
        "We encourage you to enhance your qualifications and skill set, and to consider "
        "applying for future opportunities that may be a better match for your profile. "
        "We wish you the very best in your career journey."
    )
    return " ".join(parts)


# ══════════════════════════════════════════════════════════════════
# AI OUTPUT PARSER — sirf basic fields extract karta hai
# Score aur Status AI se NAHI liya jaata
# ══════════════════════════════════════════════════════════════════

def parse_ai_output(ai_text: str, resume_text: str = "", role_key: str = "") -> dict:
    """
    AI se sirf naam, email, phone, location, education, skills,
    certifications, strengths, concerns extract karta hai.

    Score aur Status: calculate_score_from_resume() se hamesha
    override hota hai — AI ka diya score ignore kiya jaata hai.
    """
    result = {
        "status":           "REJECTED",
        "rejection_reason": "",
        "full_name":        "Not Mentioned",
        "email":            "Not Mentioned",
        "phone":            "Not Mentioned",
        "location":         "Not Mentioned",
        "total_experience": "Not Mentioned",
        "education":        "Not Mentioned",
        "skills":           "Not Mentioned",
        "certifications":   "Not Mentioned",
        "work_experience":  "Not Mentioned",
        "match_score":      "0",
        "key_strengths":    "Not Mentioned",
        "concerns":         "Not Mentioned",
        "raw_output":       ai_text,
    }

    # ── EMAIL ────────────────────────────────────────────────────
    email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', ai_text)
    if email_match:
        result["email"] = email_match.group()

    # ── PHONE ────────────────────────────────────────────────────
    phone_match = re.search(r'(\+?\d[\d\s\-]{8,14}\d)', ai_text)
    if phone_match:
        result["phone"] = phone_match.group().strip()

    # ── LINE-BY-LINE FIELD PARSING ───────────────────────────────
    for line in ai_text.strip().split("\n"):
        line = line.strip()
        if not line or ":" not in line:
            continue
        key, _, value = line.partition(":")
        key   = key.strip().lower()
        value = value.strip()
        if not value or value.lower() in ["not mentioned", "n/a", "none", "-"]:
            continue

        if "full name" in key or key == "name":
            result["full_name"] = value
        elif "email" in key and "@" in value:
            result["email"] = value
        elif any(k in key for k in ["phone", "mobile", "contact"]):
            result["phone"] = value
        elif any(k in key for k in ["location", "city"]):
            result["location"] = value
        elif "experience" in key:
            result["total_experience"] = value
            result["work_experience"]  = value
        elif "education" in key:
            result["education"] = value
        elif "skills" in key:
            result["skills"] = value
        elif "certif" in key:
            result["certifications"] = value
        elif "strength" in key:
            result["key_strengths"] = value
        elif "concern" in key:
            result["concerns"] = value
        # NOTE: "match score" aur "status" fields deliberately ignore
        # kiye hain — AI ka score/status kabhi use nahi hoga

    # ── CERTIFICATION FALLBACK — direct resume scan ───────────────
    if resume_text:
        cert_from_resume = extract_certifications_from_resume(resume_text)
        if cert_from_resume != "Not Mentioned":
            if result["certifications"] in ["Not Mentioned", "", None]:
                result["certifications"] = cert_from_resume
                print("   Certifications extracted from resume directly")
            else:
                existing = result["certifications"]
                new_parts = [
                    p.strip() for p in cert_from_resume.split("|")
                    if p.strip().lower() not in existing.lower()
                ]
                if new_parts:
                    result["certifications"] = existing + " | " + " | ".join(new_parts)

    # ── work_experience fallback ──────────────────────────────────
    if result["work_experience"] == "Not Mentioned" and result["total_experience"] != "Not Mentioned":
        result["work_experience"] = result["total_experience"]

    # ── SCORE: hamesha keyword-based, AI ka score ignore ─────────
    if resume_text and role_key:
        calculated = calculate_score_from_resume(resume_text, role_key)
        result["match_score"] = str(calculated)
        print(f"   Keyword-based score: {calculated}/100  (AI score ignored)")

    # ── STATUS: score se decide hota hai, AI se nahi ─────────────
    final_score = int(result["match_score"])
    result["status"] = "SELECTED" if final_score >= 60 else "REJECTED"
    print(f"   Status (score {final_score}/100): {result['status']}")

    return result


# ══════════════════════════════════════════════════════════════════
# DIRECT EXTRACTION — basic fields from raw resume text
# ══════════════════════════════════════════════════════════════════

def extract_from_resume_directly(resume_text: str) -> dict:
    extracted = {
        "full_name": "Not Mentioned",
        "email":     "Not Mentioned",
        "phone":     "Not Mentioned",
        "location":  "Not Mentioned",
    }

    email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', resume_text)
    if email_match:
        extracted["email"] = email_match.group()

    phone_match = re.search(
        r'(\+91[\s\-]?)?[6-9]\d{9}|(\+91[\s\-]?)?\d{10}|\d{3}[\s\-]\d{3}[\s\-]\d{4}',
        resume_text
    )
    if phone_match:
        extracted["phone"] = phone_match.group().strip()

    lines = [l.strip() for l in resume_text.split("\n") if l.strip()]
    if lines:
        first_line = lines[0]
        if len(first_line.split()) <= 5 and not any(c.isdigit() for c in first_line):
            extracted["full_name"] = first_line

    cities = [
        "delhi", "mumbai", "bangalore", "bengaluru", "hyderabad", "chennai",
        "kolkata", "pune", "ahmedabad", "jaipur", "lucknow", "noida",
        "gurgaon", "gurugram", "dehradun", "haridwar", "meerut", "agra",
        "kanpur", "allahabad", "prayagraj", "varanasi", "patna", "bhopal",
        "indore", "nagpur", "surat", "vadodara", "kochi", "coimbatore",
        "roorkee", "rishikesh", "nainital", "haldwani", "rudrapur",
    ]
    resume_lower = resume_text.lower()
    for city in cities:
        if city in resume_lower:
            extracted["location"] = city.title()
            break

    return extracted


# ══════════════════════════════════════════════════════════════════
# MAIN ANALYZE FUNCTION
# ══════════════════════════════════════════════════════════════════

def analyze_resume(resume_text: str, role_key: str) -> dict:
    """
    Full resume analysis.

    Flow:
    1. AI se sirf fields extract karo (naam, email, skills etc.)
    2. Score hamesha calculate_score_from_resume() se — AI ka score ignore
    3. Status: score >= 60 → SELECTED, warna REJECTED
    4. main.py ka rule_selected check score ke saath AND logic use karta hai
    """

    direct = extract_from_resume_directly(resume_text)

    try:
        prompt   = build_prompt(resume_text, role_key)
        response = ollama.chat(
            model="phi3",
            messages=[{"role": "user", "content": prompt}],
            options={"num_predict": 400, "temperature": 0}
        )

        ai_text = response["message"]["content"]
        print(f"\n RAW AI OUTPUT:\n{ai_text}\n{'='*40}")

        parsed = parse_ai_output(ai_text, resume_text, role_key)

        # Basic fields fallback
        for field in ["full_name", "email", "phone", "location"]:
            if parsed.get(field) in ["Not Mentioned", "", None]:
                parsed[field] = direct.get(field, "Not Mentioned")

        parsed["role_key"]     = role_key
        parsed["role_display"] = ROLES[role_key]["display_name"]

        # Professional reason generate karo
        final_score = int(parsed["match_score"])
        if parsed["status"] == "SELECTED":
            parsed["rejection_reason"] = ""
            parsed["selection_reason"] = get_selection_reason(parsed, role_key, final_score)
        else:
            parsed["selection_reason"] = ""
            parsed["rejection_reason"] = get_rejection_reason(parsed, role_key, final_score)

        print(f"   Final Status : {parsed['status']}")
        print(f"   Final Score  : {parsed['match_score']}/100")
        print(f"   Certifications: {parsed['certifications']}")

        return parsed

    except Exception as error:
        print(f"   AI failed: {error} — using direct extraction")

        role         = ROLES[role_key]
        resume_lower = resume_text.lower()
        must_have    = role["selection_criteria"]["must_have"]
        matched      = [kw for kw in must_have if kw.lower() in resume_lower]

        calculated_score = calculate_score_from_resume(resume_text, role_key)
        status           = "SELECTED" if calculated_score >= 60 else "REJECTED"

        all_keywords = role["required_skills"] + role["preferred_skills"]
        found_skills = [s for s in all_keywords if s.lower() in resume_lower]

        cert_fallback = extract_certifications_from_resume(resume_text)

        fallback_data = {
            "status":           status,
            "rejection_reason": "",
            "selection_reason": "",
            "full_name":        direct.get("full_name", "Not Mentioned"),
            "email":            direct.get("email", "Not Mentioned"),
            "phone":            direct.get("phone", "Not Mentioned"),
            "location":         direct.get("location", "Not Mentioned"),
            "total_experience": "Not Mentioned",
            "education":        "Not Mentioned",
            "skills":           ", ".join(found_skills) if found_skills else "Not Mentioned",
            "certifications":   cert_fallback,
            "work_experience":  "Not Mentioned",
            "match_score":      str(calculated_score),
            "key_strengths":    ", ".join(matched) if matched else "Not Mentioned",
            "concerns":         "Could not complete AI analysis.",
            "raw_output":       "",
            "role_key":         role_key,
            "role_display":     role["display_name"],
        }

        if status == "SELECTED":
            fallback_data["selection_reason"] = get_selection_reason(
                fallback_data, role_key, calculated_score
            )
        else:
            fallback_data["rejection_reason"] = get_rejection_reason(
                fallback_data, role_key, calculated_score
            )

        return fallback_data