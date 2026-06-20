from choosing.options import (
    get_internship_details,
    get_client_details,
    save_config
)


def main():
    print("\n===== Opportunity Hunter =====\n")
    print("1. Find Internships")
    print("2. Find Freelance Clients")

    choice = input("\nEnter choice (1/2): ").strip()

    if choice == "1":
        config = get_internship_details()

    elif choice == "2":
        config = get_client_details()

    else:
        print("Invalid choice.")
        return

    save_config(config)

    print("\nConfiguration saved successfully!")
    print("Output file: data/config.json")


if __name__ == "__main__":
    main()