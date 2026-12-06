# app/services/screening_service.py — Modernized AI Resume Screening & Scoring Engine
import re
import json
from typing import Dict, Any, Tuple, Optional
import ollama
from app.config import settings
from app.services.role_service import ROLES, RoleService
from app.core.logging import logger

class ScreeningEngine:
    """Evaluates candidate resumes using Local LLM (Phi-3) with resilient deterministic fallback."""

    @classmethod
    def calculate_deterministic_score(cls, resume_text: str, role_key: str) -> int:
        """Calculates normalized 0-100 match score based on role requirements."""
        if role_key not in ROLES or role_key == "UNKNOWN_ROLE":
            return 0

        role = ROLES[role_key]
        resume_lower = resume_text.lower()

        must_have = role["selection_criteria"]["must_have"]
        good_to_have = role["selection_criteria"]["good_to_have"]
        required_skills = role["required_skills"]
        preferred_skills = role["preferred_skills"]

        score = 0
        # 1. Must-have keywords (15 points each, up to 45)
        must_matched = [kw for kw in must_have if re.search(r'\b' + re.escape(kw.lower()) + r'\b', resume_lower)]
        score += min(len(must_matched) * 15, 45)

        # 2. Good-to-have keywords (10 points each, up to 20)
        good_matched = [kw for kw in good_to_have if re.search(r'\b' + re.escape(kw.lower()) + r'\b', resume_lower)]
        score += min(len(good_matched) * 10, 20)

        # 3. Required skills (5 points each, up to 25)
        req_matched = [s for s in required_skills if re.search(r'\b' + re.escape(s.lower()) + r'\b', resume_lower)]
        score += min(len(req_matched) * 5, 25)

        # 4. Preferred skills (2 points each, up to 10)
        pref_matched = [s for s in preferred_skills if re.search(r'\b' + re.escape(s.lower()) + r'\b', resume_lower)]
        score += min(len(pref_matched) * 2, 10)

        return min(max(score, 0), 100)

    @classmethod
    def extract_direct_fields(cls, resume_text: str) -> Dict[str, str]:
        """Regex-based high reliability extractor for contact and basic metadata."""
        extracted = {
            "full_name": "Not Mentioned",
            "email": "Not Mentioned",
            "phone": "Not Mentioned",
            "location": "Not Mentioned",
        }

        # Email
        email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', resume_text)
        if email_match:
            extracted["email"] = email_match.group()

        # Phone
        phone_match = re.search(r'(\+?\d[\d\s\-]{8,14}\d)', resume_text)
        if phone_match:
            extracted["phone"] = phone_match.group().strip()

        # Name heuristic: First non-empty clean line
        lines = [l.strip() for l in resume_text.split("\n") if l.strip()]
        if lines:
            first_line = lines[0]
            if len(first_line.split()) <= 5 and not any(c.isdigit() for c in first_line):
                extracted["full_name"] = first_line

        # Common Indian / Global Cities
        cities = [
            "delhi", "mumbai", "bangalore", "bengaluru", "hyderabad", "chennai",
            "kolkata", "pune", "ahmedabad", "jaipur", "lucknow", "noida",
            "gurgaon", "gurugram", "dehradun", "haridwar", "rishikesh", "meerut", "agra",
            "kanpur", "allahabad", "prayagraj", "varanasi", "patna", "bhopal",
            "indore", "nagpur", "surat", "vadodara", "kochi", "coimbatore", "chandigarh"
        ]
        resume_lower = resume_text.lower()
        for city in cities:
            if re.search(r'\b' + re.escape(city) + r'\b', resume_lower):
                extracted["location"] = city.title()
                break

        return extracted

    @classmethod
    def get_selection_reason(cls, candidate_data: Dict[str, Any], role_key: str, score: int) -> str:
        role = ROLES.get(role_key, {})
        role_name = role.get("display_name", "Target Position")
        name = candidate_data.get("full_name") or "The candidate"
        strengths = candidate_data.get("key_strengths", "")
        
        parts = [
            f"Following a rigorous evaluation of credentials against requirements for {role_name}, "
            f"{name} demonstrated solid competency alignment, obtaining an overall score of {score}/100."
        ]
        if strengths and strengths.lower() not in ["not mentioned", "n/a", ""]:
            parts.append(f"Notable proficiencies include: {strengths.rstrip('.')}.")
        parts.append("Candidate fulfills benchmark qualifications and is recommended for the interview panel.")
        return " ".join(parts)

    @classmethod
    def get_rejection_reason(cls, candidate_data: Dict[str, Any], role_key: str, score: int) -> str:
        role = ROLES.get(role_key, {})
        role_name = role.get("display_name", "Target Position")
        resume_text = (candidate_data.get("raw_output") or "") + " " + (candidate_data.get("skills") or "")
        resume_lower = resume_text.lower()

        must_have = role.get("selection_criteria", {}).get("must_have", [])
        must_missing = [kw for kw in must_have if not re.search(r'\b' + re.escape(kw.lower()) + r'\b', resume_lower)]

        parts = [
            f"Thank you for applying for the {role_name} opening. After comprehensive review, "
            f"your application did not meet the screening threshold (score: {score}/100, requirement: {settings.SELECTION_SCORE_THRESHOLD}/100)."
        ]
        if must_missing:
            missing_str = ", ".join(must_missing[:4])
            parts.append(f"Core domain competencies not sufficiently demonstrated: {missing_str}.")
        parts.append("We appreciate your application and welcome you to apply for future opportunities that align with your profile.")
        return " ".join(parts)

    @classmethod
    def analyze_resume(cls, resume_text: str, role_key: str) -> Dict[str, Any]:
        """Runs Ollama extraction with fallback to deterministic heuristic analysis."""
        direct = cls.extract_direct_fields(resume_text)
        calculated_score = cls.calculate_deterministic_score(resume_text, role_key)
        role = ROLES.get(role_key, ROLES["UNKNOWN_ROLE"])

        result = {
            "status": "REJECTED",
            "full_name": direct.get("full_name", "Not Mentioned"),
            "email": direct.get("email", "Not Mentioned"),
            "phone": direct.get("phone", "Not Mentioned"),
            "location": direct.get("location", "Not Mentioned"),
            "total_experience": "Not Mentioned",
            "education": "Not Mentioned",
            "skills": "Not Mentioned",
            "certifications": "Not Mentioned",
            "work_experience": "Not Mentioned",
            "match_score": str(calculated_score),
            "key_strengths": "Not Mentioned",
            "concerns": "Not Mentioned",
            "selection_reason": "",
            "rejection_reason": "",
            "raw_output": "",
            "role_key": role_key,
            "role_display": role["display_name"],
        }

        # Attempt LLM-assisted extraction if Ollama is accessible
        try:
            must_have = role["selection_criteria"]["must_have"]
            must_str = ", ".join(must_have[:8])
            prompt = f"""Extract structured information from this resume for the position of {role['display_name']}.
Return ONLY in this key-value format without intro or outro:

Full Name:
Email:
Phone:
Location:
Experience:
Education:
Skills:
Key Strengths:
Concerns:

RESUME TEXT:
{resume_text[:3500]}
"""
            response = ollama.chat(
                model=settings.OLLAMA_MODEL,
                messages=[{"role": "user", "content": prompt}],
                options={"num_predict": 400, "temperature": 0.0}
            )
            ai_text = response.get("message", {}).get("content", "")
            result["raw_output"] = ai_text

            # Parse lines
            for line in ai_text.splitlines():
                if ":" in line:
                    key, _, val = line.partition(":")
                    key = key.strip().lower()
                    val = val.strip()
                    if not val or val.lower() in ["not mentioned", "n/a", "none"]:
                        continue

                    if "full name" in key or key == "name":
                        result["full_name"] = val
                    elif "email" in key and "@" in val:
                        result["email"] = val
                    elif "phone" in key:
                        result["phone"] = val
                    elif "location" in key or "city" in key:
                        result["location"] = val
                    elif "experience" in key:
                        result["total_experience"] = val
                        result["work_experience"] = val
                    elif "education" in key:
                        result["education"] = val
                    elif "skills" in key:
                        result["skills"] = val
                    elif "strength" in key:
                        result["key_strengths"] = val
                    elif "concern" in key:
                        result["concerns"] = val

        except Exception as err:
            logger.warning(f"Ollama inference skipped or failed ({err}); using deterministic parsing.")

        # Ensure direct extractions take precedence if missing
        for f in ["full_name", "email", "phone", "location"]:
            if result.get(f) in ["Not Mentioned", "", None]:
                result[f] = direct.get(f, "Not Mentioned")

        # Fallback for skills if LLM missed them
        if result["skills"] == "Not Mentioned":
            found_skills = [s for s in role["required_skills"] if re.search(r'\b' + re.escape(s.lower()) + r'\b', resume_text.lower())]
            if found_skills:
                result["skills"] = ", ".join(found_skills)

        # Baseline status assignment
        status = "SELECTED" if calculated_score >= settings.SELECTION_SCORE_THRESHOLD else "REJECTED"
        result["status"] = status
        result["match_score"] = str(calculated_score)

        if status == "SELECTED":
            result["selection_reason"] = cls.get_selection_reason(result, role_key, calculated_score)
        else:
            result["rejection_reason"] = cls.get_rejection_reason(result, role_key, calculated_score)

        return result

