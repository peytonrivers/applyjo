from agents.lg import complete_application

if __name__ == "__main__":

    user_id = "YOUR_USER_ID"
    url = "YOUR_TEST_URL"
    company_name = "Amazon"
    company_position = "Software Engineer"

    final_action = complete_application(
        user_id=user_id,
        url=url,
        company_name=company_name,
        company_position=company_position
    )

    print(f"Final action: {final_action}")
    print(f"Success: {final_action == 'complete'}")