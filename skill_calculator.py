# skill_calculator.py

candidate_profile = {
    "candidate_name": "Alex",
    "target_role": "Lead Engineer",
    "skills": {
        "Python": 4,      # Scale of 1-5
        "React": 5,
        "NodeJS": 5,
        "SQL": 3,
        "Docker": 2
    }
}


# Grabbing the skills dictionary from our profile
all_skills = candidate_profile["skills"]
# print("all_skills:", all_skills)

# Dict Comprehension: { key: value for key, value in dictionary if condition }


core_skills = {skill: rating for skill,
               rating in all_skills.items() if rating >= 4}

# print("Core Skills (Rating >= 4):")
print("this si the core skills ::", core_skills)

core_ratings = [rating for skill, rating in core_skills.items()]
print("Core Ratings:", core_ratings)


# core_ratings = [rating for skill, rating in core_skills.items()]

# print("\nCore Ratings List:")
# print(core_ratings)  # This will output: [4, 5, 5]

# Calculate the average
if core_ratings:  # Prevention against division by zero
    average_score = sum(core_ratings) / len(core_ratings)
    print(f"\nAverage Core Skill Score: {average_score:.2f}")
else:
    print("\nNo core skills found.")
