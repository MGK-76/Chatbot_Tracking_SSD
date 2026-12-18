
import re


def detect_emails(text):

    # Define a regular expression pattern for email addresses
    email_pattern = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"

    # Find all email addresses in the provided text
    emails = re.findall(email_pattern, text)

    return emails


def main():

    # Example text containing fictional information
    test_text = """
    My email is student@example.com.
    Another email is security@test.org.
    I am learning cybersecurity.
    """

    print("========== EMAIL DETECTOR ==========")

    # Run the email detector
    detected_emails = detect_emails(test_text)

    # Display the results
    if detected_emails:

        print("Potential email addresses found:")

        for email in detected_emails:
            print(email)

    else:

        print("No email addresses detected.")


if __name__ == "__main__":
    main()
