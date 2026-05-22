# ai_parser.py — Simple resume analyzer for local Ollama models

import ollama
import re
from config import ROLES


def build_prompt(resume_text: str, role_key: str) -> str:
    role = ROLES[role_key]
    must_have = role["selection_criteria"]["must_have"]
    must_have_str = ", ".join(must_have)

    prompt = f"""Extract information from this resume and return ONLY the fields below. No extra text.

STATUS: SELECTED or REJECTED (SELECTED if candidate fits {role['display_name']} role)
Full Name: \nEmail: \nPhone: \nLocation: \nExperience: \nEducation: \nSkills: \nMatch Score: (0-100)\nKey Strengths: \nConcerns: \n
RESUME:
{resume_text[:2000]}

Selection Rule: Candidate should be SELECTED only if their resume clearly matches the {role['display_name']} role.
Must have at least some of these keywords to be SELECTED: {must_have_str}
Fill every field. Write "Not Mentioned" only if truly not found.
IMPORTANT: STATUS must be either SELECTED or REJECTED — never "Not Mentioned".
IMPORTANT: Match Score must be a number from 0 to 100 — never "Not Mentioned"."""

    return prompt


def calculate_score_from_resume(resume_text: str, role_key: str) -> int:
    """Calculate match score from resume keywords."""
    role = ROLES[role_key]
    resume_lower = resume_text.lower()

    must_have     = role["selection_criteria"]["must_have"]
    good_to_have  = role["selection_criteria"]["good_to_have"]
    required_skills  = role["required_skills"]
    preferred_skills = role["preferred_skills"]

    score = 0

    # Must-have: 15 points each (max 45)
    must_matched = [kw for kw in must_have if kw.lower() in resume_lower]
    score += min(len(must_matched) * 15, 45)

    # Good-to-have: 10 points each (max 20)
    good_matched = [kw for kw in good_to_have if kw.lower() in resume_lower]
    score += min(len(good_matched) * 10, 20)

    # Required skills: 5 points each (max 25)
    req_matched = [s for s in required_skills if s.lower() in resume_lower]
    score += min(len(req_matched) * 5, 25)

    # Preferred skills: 2 points each (max 10)
    pref_matched = [s for s in preferred_skills if s.lower() in resume_lower]
    score += min(len(pref_matched) * 2, 10)

    return min(score, 100)


def get_selection_reason(candidate_data: dict, role_key: str, score: int) -> str:
    """Generate professional selection reason based on candidate data."""
    role = ROLES[role_key]
    role_name = role["display_name"]
    name = candidate_data.get("full_name", "The candidate")
    strengths = candidate_data.get("key_strengths", "")
    education = candidate_data.get("education", "")
    experience = candidate_data.get("total_experience", "")

    reason_parts = []

    reason_parts.append(
        f"After a thorough evaluation of the submitted resume, {name} has demonstrated "
        f"a strong alignment with the requirements of the {role_name} position, achieving "
        f"a match score of {score}/100."
    )

    if strengths and strengths.lower() not in ["not mentioned", "n/a", ""]:
        reason_parts.append(
            f"The candidate exhibits notable strengths including {strengths.rstrip('.')}."
        )

    if education and education.lower() not in ["not mentioned", "n/a", ""]:
        short_edu = education[:120] + "..." if len(education) > 120 else education
        reason_parts.append(
            f"Educational background: {short_edu}"
        )

    if experience and experience.lower() not in ["not mentioned", "n/a", ""]:
        short_exp = experience[:120] + "..." if len(experience) > 120 else experience
        reason_parts.append(
            f"Professional experience: {short_exp}"
        )

    reason_parts.append(
        f"Based on the above assessment, the candidate has been shortlisted for the next "
        f"stage of the recruitment process."
    )

    return " ".join(reason_parts)


def get_rejection_reason(candidate_data: dict, role_key: str, score: int) -> str:
    """Generate professional rejection reason based on score and missing criteria."""
    role = ROLES[role_key]
    role_name = role["display_name"]
    resume_text = candidate_data.get("raw_output", "")
    resume_lower = resume_text.lower()

    must_have = role["selection_criteria"]["must_have"]
    must_missing = [kw for kw in must_have if kw.lower() not in resume_lower]

    required_skills = role["required_skills"]
    skills_missing = [s for s in required_skills if s.lower() not in resume_lower]

    reason_parts = []

    reason_parts.append(
        f"Thank you for your interest in the {role_name} position. After a careful review "
        f"of your application, we regret to inform you that your profile did not meet the "
        f"minimum qualification criteria at this time, with a match score of {score}/100 "
        f"(minimum required: 70/100)."
    )

    if score < 40:
        reason_parts.append(
            "The submitted resume reflects a significant gap between your current profile "
            "and the core competencies required for this role."
        )
    elif score < 55:
        reason_parts.append(
            "While your profile shows some relevant background, it does not sufficiently "
            "address the key requirements for this position."
        )
    else:
        reason_parts.append(
            "Your profile demonstrates partial alignment with the role requirements; "
            "however, it falls short of the threshold needed to proceed to the next stage."
        )

    if must_missing:
        missing_str = ", ".join(must_missing)
        reason_parts.append(
            f"Key competencies not clearly demonstrated in your resume: {missing_str}."
        )

    if skills_missing:
        missing_skills_str = ", ".join(skills_missing[:4])
        reason_parts.append(
            f"Required skills not evidenced: {missing_skills_str}."
        )

    reason_parts.append(
        "We encourage you to enhance your qualifications and skill set, and to consider "
        "applying for future opportunities that may be a better match for your profile. "
        "We wish you the very best in your career journey."
    )

    return " ".join(reason_parts)


def parse_ai_output(ai_text: str, resume_text: str = "", role_key: str = "") -> dict:
    result = {
        "status": "REJECTED",
        "rejection_reason": "",
        "full_name": "Not Mentioned",
        "email": "Not Mentioned",
        "phone": "Not Mentioned",
        "location": "Not Mentioned",
        "total_experience": "Not Mentioned",
        "education": "Not Mentioned",
        "skills": "Not Mentioned",
        "certifications": "Not Mentioned",
        "work_experience": "Not Mentioned",
        "match_score": "0",
        "key_strengths": "Not Mentioned",
        "concerns": "Not Mentioned",
        "raw_output": ai_text
    }

    # 1. Extract plain text regex values
    email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', ai_text)
    if email_match:
        result["email"] = email_match.group()

    phone_match = re.search(r'(\+?\d[\d\s\-]{8,14}\d)', ai_text)
    if phone_match:
        result["phone"] = phone_match.group().strip()

    # 2. Line-by-Line AI Output Processing Loop
    lines = ai_text.strip().split("\n")
    for line in lines:
        line = line.strip()
        if not line or ":" not in line:
            continue
        key, _, value = line.partition(":")
        key = key.strip().lower()
        value = value.strip()
        if not value or value.lower() in ["not mentioned", "n/a", "none", "-"]:
            continue

        if "full name" in key or key == "name":
            result["full_name"] = value
        elif "email" in key:
            if "@" in value:
                result["email"] = value
        elif "phone" in key or "mobile" in key or "contact" in key:
            result["phone"] = value
        elif "location" in key or "city" in key:
            result["location"] = value
        elif "experience" in key:
            result["total_experience"] = value
            result["work_experience"] = value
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

    if result["work_experience"] == "Not Mentioned" and result["total_experience"] != "Not Mentioned":
        result["work_experience"] = result["total_experience"]

    # 3. CRITICAL FIXED STEP: Force precise mathematical scoring over AI numbers
    if resume_text and role_key:
        calculated = calculate_score_from_resume(resume_text, role_key)
        result["match_score"] = str(calculated)
        print(f"   🎯 Token Bias Shield: Calculated score from keywords: {calculated}/100")
    else:
        result["match_score"] = "0"

    # 4. Sync baseline status mapping
    final_score = int(result["match_score"])
    result["status"] = "SELECTED" if final_score >= 70 else "REJECTED"
    
    return result


def extract_from_resume_directly(resume_text: str) -> dict:
    extracted = {
        "full_name": "Not Mentioned",
        "email": "Not Mentioned",
        "phone": "Not Mentioned",
        "location": "Not Mentioned",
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
        "indore", "nagpur", "surat", "vadodara", "kochi", "coimbatore"
    ]
    resume_lower = resume_text.lower()
    for city in cities:
        if city in resume_lower:
            extracted["location"] = city.title()
            break

    return extracted


def analyze_resume(resume_text: str, role_key: str) -> dict:
    """Full resume analysis — AI extracts fields, score decides status."""
    direct = extract_from_resume_directly(resume_text)

    try:
        prompt = build_prompt(resume_text, role_key)

        response = ollama.chat(
            model="phi3",
            messages=[{"role": "user", "content": prompt}],
            options={"num_predict": 400, "temperature": 0}
        )

        ai_text = response["message"]["content"]
        print(f"\n RAW AI OUTPUT:\n{ai_text}\n{'='*40}")

        parsed = parse_ai_output(ai_text, resume_text, role_key)

        for field in ["full_name", "email", "phone", "location"]:
            if parsed.get(field) in ["Not Mentioned", "", None]:
                parsed[field] = direct.get(field, "Not Mentioned")

        parsed["role_key"] = role_key
        parsed["role_display"] = ROLES[role_key]["display_name"]

        # Generate proper professional reasons based on deterministic score
        final_score = int(parsed["match_score"])
        if parsed["status"] == "SELECTED":
            parsed["rejection_reason"] = ""
            parsed["selection_reason"] = get_selection_reason(parsed, role_key, final_score)
        else:
            parsed["selection_reason"] = ""
            parsed["rejection_reason"] = get_rejection_reason(parsed, role_key, final_score)

        print(f"   Final Status : {parsed['status']}")
        print(f"   Final Score  : {parsed['match_score']}/100")

        return parsed

    except Exception as error:
        print(f"   AI failed: {error} — using direct extraction")
        role = ROLES[role_key]
        resume_lower = resume_text.lower()
        must_have = role["selection_criteria"]["must_have"]
        matched = [kw for kw in must_have if kw.lower() in resume_lower]

        calculated_score = calculate_score_from_resume(resume_text, role_key)
        status = "SELECTED" if calculated_score >= 70 else "REJECTED"

        all_keywords = role["required_skills"] + role["preferred_skills"]
        found_skills = [s for s in all_keywords if s.lower() in resume_lower]

        fallback_data = {
            "status": status,
            "rejection_reason": "",
            "selection_reason": "",
            "full_name": direct.get("full_name", "Not Mentioned"),
            "email": direct.get("email", "Not Mentioned"),
            "phone": direct.get("phone", "Not Mentioned"),
            "location": direct.get("location", "Not Mentioned"),
            "total_experience": "Not Mentioned",
            "education": "Not Mentioned",
            "skills": ", ".join(found_skills) if found_skills else "Not Mentioned",
            "certifications": "Not Mentioned",
            "work_experience": "Not Mentioned",
            "match_score": str(calculated_score),
            "key_strengths": ", ".join(matched) if matched else "Not Mentioned",
            "concerns": "Could not complete AI analysis.",
            "raw_output": "",
            "role_key": role_key,
            "role_display": role["display_name"]
        }

        if status == "SELECTED":
            fallback_data["selection_reason"] = get_selection_reason(fallback_data, role_key, calculated_score)
        else:
            fallback_data["rejection_reason"] = get_rejection_reason(fallback_data, role_key, calculated_score)

        return fallback_data