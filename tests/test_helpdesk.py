#run these browser tests against a disposable Helpdesk instance
#the app must be running with two student accounts and one agent account
import os
import unittest
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright


class HelpdeskTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        #start Playwright and launch one Chromium browser for all eight tests
        #CHROMIUM_PATH can point to a specific Chromium installation.
        cls.driver = sync_playwright().start()
        cls.addClassCleanup(cls.driver.stop)
        cls.browser = cls.driver.chromium.launch(
            executable_path=os.getenv("CHROMIUM_PATH") or None
        )
        cls.addClassCleanup(cls.browser.close)

        #use the local Flask address unless HELPDESK_URL is set.
        cls.base = os.getenv("HELPDESK_URL", "http://127.0.0.1:5000")

    def setUp(self):
        #give each test a fresh browser session so it starts signed out
        #closing the context after the test also closes its pages
        self.context = self.browser.new_context(base_url=self.base)
        self.addCleanup(self.context.close)
        self.page = self.context.new_page()

    def login(self, role="student"):
        #choose the test account from the role passed in. For example: login("agent") reads AGENT_EMAIL and AGENT_PASSWORD
        self.page.goto("/login")
        self.page.get_by_label("Email").fill(os.environ[role.upper() + "_EMAIL"])
        self.page.get_by_label("Password").fill(os.environ[role.upper() + "_PASSWORD"])
        self.button("Sign in")

        #visible Sign out button indicates that sign-in succeeded.
        expect(self.page.get_by_role("button", name="Sign out")).to_be_visible()

    def button(self, name):
        #click the button whose accessible name matches the supplied text exactly
        self.page.get_by_role("button", name=name, exact=True).click()

    def create_ticket(self, description="Cannot connect to campus Wi-Fi."):
        #add a random suffix so the test can identify its own ticket.
        subject = "Browser test " + uuid4().hex[:12]
        self.page.goto("/tickets/new")
        self.page.get_by_label("Subject").fill(subject)
        self.page.get_by_label("Description").fill(description)
        self.button("Submit Ticket")

        #open the new ticket, check its initial status and return its subject so the calling test can find it again
        self.page.get_by_role("link", name=subject).click()
        expect(self.page.get_by_text("Status: Open", exact=True)).to_be_visible()
        return subject

    def test_authentication(self):
        #try the student's email with an incorrect password and check the error
        self.page.goto("/login")
        self.page.get_by_label("Email").fill(os.environ["STUDENT_EMAIL"])
        self.page.get_by_label("Password").fill("incorrect-test-password")
        self.button("Sign in")
        expect(self.page.get_by_role("alert")).to_contain_text("Incorrect")

        #sign in successfully, sign out, then check that opening the ticket list brings the user back to the login form
        self.login()
        self.button("Sign out")
        self.page.goto("/tickets")
        expect(self.page.get_by_label("Password")).to_be_visible()

    def test_required_ticket_fields(self):
        self.login()
        self.page.goto("/tickets/new")

        #leave the description empty and check the browser's built-in
        #validation flag for a missing required value.
        self.page.get_by_label("Subject").fill("Missing description")
        self.button("Submit Ticket")
        self.assertTrue(self.page.get_by_label("Description").evaluate(
            "(field) => field.validity.valueMissing"))

        #spaces give the field a value. Check that the Helpdesk still displays a validation error when the description contains only spaces
        self.page.get_by_label("Description").fill("   ")
        self.button("Submit Ticket")
        expect(self.page.get_by_role("alert")).to_contain_text("required")

    def test_search(self):
        #create a ticket and check that searching by its subject finds it
        self.login()
        subject = self.create_ticket()
        self.page.goto("/tickets")
        field = self.page.get_by_role("searchbox")
        field.fill(subject)
        self.button("Search")
        expect(self.page.get_by_role("link", name=subject)).to_be_visible()

        #search for a random value to check the empty-results message
        field.fill(uuid4().hex)
        self.button("Search")
        expect(self.page.get_by_text("No tickets found.")).to_be_visible()

        #clearing the search should bring the original ticket back into the list
        self.page.get_by_role("link", name="Clear search").click()
        expect(self.page.get_by_role("link", name=subject)).to_be_visible()

    def test_description_search(self):
        #put a distinct room reference in the description, then search for that reference to check that the search also covers descriptions
        self.login()
        description = "Room " + uuid4().hex[:12]
        subject = self.create_ticket(description)
        self.page.goto("/tickets")
        self.page.get_by_role("searchbox").fill(description)
        self.button("Search")
        expect(self.page.get_by_role("link", name=subject)).to_be_visible()

    def test_ticket_conversation(self):
        #create a ticket as a student and save its URL to revisit after the agent replies
        self.login()
        subject = self.create_ticket()
        detail = self.page.url

        #submit a spaces-only comment and check for the expected validation message. "2,000" is part of the message this test looks for
        self.page.get_by_label("Comment", exact=True).fill("   ")
        self.button("Add comment")
        expect(self.page.get_by_role("alert")).to_contain_text("2,000")

        #add a valid comment, then sign out so the agent can open the same ticket
        self.page.get_by_label("Comment", exact=True).fill("Room 214.")
        self.button("Add comment")
        self.page.goto("/")
        self.button("Sign out")

        #check that the agent can find the ticket and read the student's comment
        self.login("agent")
        self.page.get_by_role("link", name="Agent ticket queue").click()
        self.page.get_by_role("link", name=subject).click()
        expect(self.page.get_by_text("Room 214.", exact=True)).to_be_visible()

        #reply as the agent and mark the ticket as resolved
        self.page.get_by_label("Reply", exact=True).fill("Connection restored.")
        self.button("Send reply")
        self.page.get_by_label("Ticket status").select_option("Resolved")
        self.button("Update status")
        self.page.goto("/")
        self.button("Sign out")

        #return as the original student and check that the reply and new status are visible, the student's page should have no Update status button
        self.login()
        self.page.goto(detail)
        expect(self.page.get_by_text("Connection restored.", exact=True)).to_be_visible()
        expect(self.page.get_by_text("Status: Resolved", exact=True)).to_be_visible()
        expect(self.page.get_by_role("button", name="Update status")).to_have_count(0)

    def test_agent_create_restriction(self):
        #ppen the student ticket creation URL as an agent
        #HTTP 403 means the server refused access
        self.login("agent")
        self.assertEqual(self.page.goto("/tickets/new").status, 403)

    def test_student_ticket_visibility(self):
        #create a ticket as the first student and save its direct URL
        self.login()
        subject = self.create_ticket()
        detail = self.page.url
        self.page.goto("/")
        self.button("Sign out")

        #check that the second student's ticket list has no link to that ticket
        self.login("student2")
        self.page.goto("/tickets")
        expect(self.page.get_by_role("link", name=subject)).to_have_count(0)

        #opening the saved URL must also return 403 (Forbidden) or 404 (Not Found)
        self.assertIn(self.page.goto(detail).status, (403, 404))

    def test_keyboard_login(self):
        #navigate using only the keyboard. Check that Tab moves focus from Email to Password and then to the Sign in button
        self.page.goto("/login")
        self.page.keyboard.press("Tab")
        expect(self.page.get_by_label("Email")).to_be_focused()
        self.page.keyboard.type(os.environ["STUDENT_EMAIL"])
        self.page.keyboard.press("Tab")
        expect(self.page.get_by_label("Password")).to_be_focused()
        self.page.keyboard.type(os.environ["STUDENT_PASSWORD"])
        self.page.keyboard.press("Tab")
        expect(self.page.get_by_role("button", name="Sign in")).to_be_focused()

        #press Enter to submit the form and check that sign in succeeded
        self.page.keyboard.press("Enter")
        expect(self.page.get_by_role("button", name="Sign out")).to_be_visible()


#when the file is run directly show each test name and its result in the terminal
if __name__ == "__main__":
    unittest.main(verbosity=2)