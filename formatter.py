# formatter.py
import json


class ResumeProfile:
    def __init__(self, name, target_role, skills):
        self.name = name
        self.target_role = target_role
        self.skills = skills

    def get_skills_summary(self):
        return [f"Skill: {skill}" for skill in self.skills]

    # Let's write a dummy raw_profile.json file first so we can read it
dummy_data = {
    "name": "Alex Singh",
    "target_role": "Lead Software Engineer",
    "skills": {"Python": 5, "React": 4, "NodeJS": 5}
}

# with open("dummy_data.json", "r") as file:
#     data = json.load(file)

with open("input_resume.json", "r") as file:
    data = json.load(file)

    # with open("dummy_data.json", "w") as file:
    #     json.dump(dummy_data, file, indent=4)

profile = ResumeProfile(
    name=data["name"],
    target_role=data["target_role"],
    skills=data["skills"]
)

print(profile.get_skills_summary())
