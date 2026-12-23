from agents.lg import complete_application

if __name__ == "__main__":

    user_id = "b9da5d57-e4a2-4fb7-be10-450d9bf74f9b"
    url = "https://assurant.wd1.myworkdayjobs.com/en-US/Assurant_Careers/job/Atlanta-GA/Summer-2027-Intern--Software-Engineering-Intern_R-115727-1"
    company_name = "Assurant"
    company_position = "Summer 2027 Intern: Software Engineering Intern"

    final_action = complete_application(
        user_id=user_id,
        url=url,
        company_name=company_name,
        company_position=company_position
    )

    print(f"Final action: {final_action}")
    print(f"Success: {final_action == 'complete'}")