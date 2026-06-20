import json
from pathlib import Path


def ask_required(prompt):
    while True:
        answer = input(prompt).strip()

        if answer:
            return answer

        print("\nThis field is required.\n")


def parse_list(prompt):
    while True:
        answer = input(prompt).strip()

        if answer:
            return [
                item.strip()
                for item in answer.split(",")
                if item.strip()
            ]

        print("\nThis field is required.\n")


def get_internship_details():
    print("\n========== Internship Assessment ==========\n")

    resume_path = ask_required(
        "Resume path: "
    )

    internship_type = ask_required(
        "Internship type (full time, part time): "
    )

    experience_level = ask_required(
        "Experience level (student, fresher, experienced): "
    )

    domains = parse_list(
        "Preferred domains (comma separated)\n"
        "Example: backend, ai, ml, research\n> "
    )

    preferred_roles = parse_list(
        "Desired roles (comma separated)\n"
        "Example: backend engineer, ml engineer, research intern\n> "
    )

    preferred_companies = parse_list(
        "Preferred companies (comma separated)\n"
        "Example: Microsoft, Nvidia, Amazon, Google\n> "
    )

    preferred_technologies = parse_list(
        "Preferred technologies (comma separated)\n"
        "Example: Python, Docker, PyTorch, Kubernetes\n> "
    )

    locations = parse_list(
        "Preferred locations (comma separated)\n"
        "Example: Remote, India, USA\n> "
    )

    notes = ask_required(
        "Extra notes\n"
        "Example: MNC only, research focused, visa sponsorship preferred\n> "
    )

    config = {
        "mode": "internship",
        "resume_path": resume_path,
        "internship_type": internship_type,
        "experience_level": experience_level,
        "domains": domains,
        "preferred_roles": preferred_roles,
        "preferred_companies": preferred_companies,
        "preferred_technologies": preferred_technologies,
        "locations": locations,
        "notes": notes
    }

    return config


def get_client_details():
    print("\n========== Client Assessment ==========\n")

    resume_path = ask_required(
        "Resume path: "
    )

    description = ask_required(
        "Describe what you do: "
    )

    services = parse_list(
        "Services you provide (comma separated)\n"
        "Example: backend development, ai automation, devops\n> "
    )

    industries = parse_list(
        "Target industries (comma separated)\n"
        "Example: SaaS, Healthcare, Finance, AI startups\n> "
    )

    target_companies = parse_list(
        "Target company types (comma separated)\n"
        "Example: startups, small businesses, enterprises\n> "
    )

    company_size = parse_list(
        "Preferred company size (comma separated)\n"
        "Example: 1-10 employees, 50-100 employees\n> "
    )

    target_people = parse_list(
        "Target people (comma separated)\n"
        "Example: founders, CTOs, engineering managers\n> "
    )

    locations = parse_list(
        "Target countries (comma separated)\n"
        "Example: USA, India, UK\n> "
    )

    notes = ask_required(
        "Extra notes: "
    )

    config = {
        "mode": "clients",
        "resume_path": resume_path,
        "description": description,
        "services": services,
        "industries": industries,
        "target_companies": target_companies,
        "company_size": company_size,
        "target_people": target_people,
        "locations": locations,
        "notes": notes
    }

    return config


def save_config(config):
    root_dir = Path(__file__).parent.parent

    output_dir = root_dir / "data"
    output_dir.mkdir(exist_ok=True)

    output_file = output_dir / "config.json"

    with open(output_file, "w") as f:
        json.dump(config, f, indent=4)

    print(f"\nConfiguration saved successfully.")
    print(f"Saved to: {output_file}")