"""Vinted automation module."""

import os
import time
import logging
from typing import Optional
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

# Vinted selectors
# If site updates, find these by inspecting the page with browser DevTools (F12)
# Right-click element -> Inspect -> Copy selector or XPath
SELECTORS = {
    # Login page selectors
    "login_button": "a[href*='/member/general/login']",  # Login link
    "email_input": "input[name='login']",  # Email/username input
    "password_input": "input[name='password']",  # Password input
    "login_submit": "button[type='submit']",  # Login submit
    
    # Upload/create listing selectors
    "upload_button": "a[href*='/items/new']",  # Create listing button
    "photo_upload": "input[type='file'][accept*='image']",  # Photo upload input
    "title_input": "input[id*='title']",  # Item title
    "description_textarea": "textarea[id*='description']",  # Description
    "price_input": "input[id*='price']",  # Price field
    "brand_input": "input[id*='brand']",  # Brand field
    "size_select": "select[id*='size']",  # Size dropdown
    "condition_select": "select[id*='status']",  # Condition dropdown
    "category_button": "button[data-testid='item-category']",  # Category selector
    
    # Submit
    "submit_button": "button[type='submit'][data-testid='item-upload']",
    "preview_button": "button[data-testid='item-preview']",
    
    # CAPTCHA/verification detection
    "captcha_container": "div[class*='captcha']",
    "verification_code": "input[name='code']",
}


class VintedAutomation:
    """
    Vinted automation using Selenium.
    
    Handles login, listing creation, and submission for Vinted.
    """
    
    def __init__(self, logger: logging.Logger, dry_run: bool = False):
        """
        Initialize Vinted automation.
        
        Args:
            logger: Logger instance for this job
            dry_run: If True, stop before final submission
        """
        self.logger = logger
        self.dry_run = dry_run
        self.driver: Optional[webdriver.Chrome] = None
        self.wait: Optional[WebDriverWait] = None
        
        # Load credentials from environment
        self.email = os.getenv("VINTED_EMAIL")
        self.password = os.getenv("VINTED_PASSWORD")
        
        if not self.email or not self.password:
            raise ValueError("VINTED_EMAIL and VINTED_PASSWORD must be set in .env")
    
    def _init_driver(self):
        """Initialize Chrome WebDriver."""
        automation_mode = os.getenv("AUTOMATION_MODE", "host")
        
        options = webdriver.ChromeOptions()
        
        if automation_mode == "container":
            # Container mode: use remote Selenium
            selenium_host = os.getenv("SELENIUM_HOST", "selenium")
            selenium_port = os.getenv("SELENIUM_PORT", "4444")
            self.logger.info(f"Using containerized Selenium at {selenium_host}:{selenium_port}")
            self.driver = webdriver.Remote(
                command_executor=f"http://{selenium_host}:{selenium_port}/wd/hub",
                options=options
            )
        else:
            # Host mode: use local ChromeDriver
            chromedriver_path = os.getenv("CHROMEDRIVER_PATH", "chromedriver")
            self.logger.info(f"Using local ChromeDriver at {chromedriver_path}")
            
            # Don't run headless - user needs to see what's happening
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            
            # Use specific ChromeDriver if provided
            if chromedriver_path != "chromedriver":
                from selenium.webdriver.chrome.service import Service
                service = Service(chromedriver_path)
                self.driver = webdriver.Chrome(service=service, options=options)
            else:
                self.driver = webdriver.Chrome(options=options)
        
        self.driver.maximize_window()
        self.wait = WebDriverWait(self.driver, 20)
        self.logger.info("Chrome WebDriver initialized")
    
    def _check_for_captcha(self) -> bool:
        """
        Check if CAPTCHA or verification is present.
        
        Returns:
            True if intervention required, False otherwise
        """
        try:
            self.driver.find_element(By.CSS_SELECTOR, SELECTORS["captcha_container"])
            self.logger.warning("CAPTCHA detected! Manual intervention required.")
            return True
        except NoSuchElementException:
            pass
        
        try:
            self.driver.find_element(By.CSS_SELECTOR, SELECTORS["verification_code"])
            self.logger.warning("Verification code required! Manual intervention needed.")
            return True
        except NoSuchElementException:
            pass
        
        return False
    
    def _wait_for_manual_intervention(self, message: str, timeout: int = 300):
        """
        Pause automation and wait for manual intervention.
        
        Args:
            message: Message to log
            timeout: Maximum wait time in seconds
        """
        self.logger.info(f"⚠️  {message}")
        self.logger.info(f"Please complete the action in the browser window within {timeout}s")
        self.logger.info("Waiting for manual intervention...")
        time.sleep(timeout)
    
    def login_if_needed(self) -> dict:
        """
        Log into Vinted if not already logged in.
        
        Returns:
            Result dict with status and message
        """
        self.logger.info("Checking Vinted login status...")
        
        try:
            self.driver.get("https://www.vinted.com")
            time.sleep(3)
            
            # Check if already logged in by looking for upload button
            try:
                self.driver.find_element(By.CSS_SELECTOR, SELECTORS["upload_button"])
                self.logger.info("Already logged in to Vinted")
                return {"status": "success", "message": "Already logged in"}
            except NoSuchElementException:
                pass
            
            # Click login button
            self.logger.info("Navigating to login...")
            login_btn = self.wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, SELECTORS["login_button"]))
            )
            login_btn.click()
            time.sleep(2)
            
            # Check for CAPTCHA before login
            if self._check_for_captcha():
                self._wait_for_manual_intervention(
                    "CAPTCHA detected. Please complete it manually."
                )
            
            # Enter credentials
            self.logger.info("Entering credentials...")
            email_input = self.wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, SELECTORS["email_input"]))
            )
            email_input.clear()
            email_input.send_keys(self.email)
            
            password_input = self.driver.find_element(By.CSS_SELECTOR, SELECTORS["password_input"])
            password_input.clear()
            password_input.send_keys(self.password)
            
            # Submit login
            self.logger.info("Submitting login...")
            submit_btn = self.driver.find_element(By.CSS_SELECTOR, SELECTORS["login_submit"])
            submit_btn.click()
            
            time.sleep(3)
            
            # Check for post-login verification
            if self._check_for_captcha():
                self._wait_for_manual_intervention(
                    "Post-login verification detected. Please complete it manually."
                )
            
            # Verify login success
            try:
                self.wait.until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, SELECTORS["upload_button"]))
                )
                self.logger.info("Vinted login successful")
                return {"status": "success", "message": "Login successful"}
            except TimeoutException:
                return {"status": "error", "message": "Login verification failed"}
                
        except Exception as e:
            self.logger.error(f"Vinted login error: {str(e)}", exc_info=True)
            return {"status": "error", "message": f"Login failed: {str(e)}"}
    
    def prepare_listing(self, image_path: str, description: str, price: float) -> dict:
        """
        Navigate to listing creation and fill out the form.
        
        Args:
            image_path: Path to product image
            description: Product description
            price: Product price
            
        Returns:
            Result dict with status and message
        """
        try:
            self.logger.info("Navigating to upload page...")
            upload_btn = self.wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, SELECTORS["upload_button"]))
            )
            upload_btn.click()
            time.sleep(3)
            
            # Upload photo
            self.logger.info(f"Uploading photo: {image_path}")
            photo_input = self.wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, SELECTORS["photo_upload"]))
            )
            photo_input.send_keys(str(Path(image_path).absolute()))
            time.sleep(3)
            
            # Fill title (use first 60 chars of description)
            self.logger.info("Filling title...")
            title = description[:60].strip()
            title_input = self.wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, SELECTORS["title_input"]))
            )
            title_input.clear()
            title_input.send_keys(title)
            
            # Fill description
            self.logger.info("Filling description...")
            desc_textarea = self.driver.find_element(By.CSS_SELECTOR, SELECTORS["description_textarea"])
            desc_textarea.clear()
            desc_textarea.send_keys(description)
            
            # Fill price
            self.logger.info(f"Setting price: €{price}")
            price_input = self.driver.find_element(By.CSS_SELECTOR, SELECTORS["price_input"])
            price_input.clear()
            price_input.send_keys(str(price))
            
            # Note: Category, brand, size, condition may need manual selection
            # or more sophisticated automation depending on the item
            self.logger.info("Basic listing form filled")
            self.logger.info("NOTE: You may need to manually select category, brand, size, condition")
            
            return {"status": "success", "message": "Listing prepared"}
            
        except Exception as e:
            self.logger.error(f"Error preparing Vinted listing: {str(e)}", exc_info=True)
            return {"status": "error", "message": f"Failed to prepare listing: {str(e)}"}
    
    def submit_listing(self) -> dict:
        """
        Submit the listing (or stop if dry_run=True).
        
        Returns:
            Result dict with status and message
        """
        if self.dry_run:
            self.logger.info("🔍 DRY RUN MODE: Would submit listing here")
            self.logger.info("Review the listing form in the browser window")
            time.sleep(10)  # Give user time to review
            return {"status": "success", "message": "Dry run - listing not submitted"}
        
        try:
            self.logger.info("Submitting Vinted listing...")
            submit_btn = self.wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, SELECTORS["submit_button"]))
            )
            submit_btn.click()
            
            time.sleep(5)
            
            self.logger.info("Vinted listing submitted successfully")
            return {"status": "success", "message": "Listing submitted to Vinted"}
            
        except Exception as e:
            self.logger.error(f"Error submitting Vinted listing: {str(e)}", exc_info=True)
            return {"status": "error", "message": f"Failed to submit listing: {str(e)}"}
    
    def run(self, image_path: str, description: str, price: float) -> dict:
        """
        Run the complete automation workflow.
        
        Args:
            image_path: Path to product image
            description: Product description
            price: Product price
            
        Returns:
            Final result dict with overall status
        """
        try:
            self._init_driver()
            
            # Step 1: Login
            result = self.login_if_needed()
            if result["status"] != "success":
                return result
            
            # Step 2: Prepare listing
            result = self.prepare_listing(image_path, description, price)
            if result["status"] != "success":
                return result
            
            # Step 3: Submit
            result = self.submit_listing()
            return result
            
        except Exception as e:
            self.logger.error(f"Unexpected error in Vinted automation: {str(e)}", exc_info=True)
            return {"status": "error", "message": f"Automation failed: {str(e)}"}
        
        finally:
            # Keep browser open for a bit so user can see result
            if self.driver:
                self.logger.info("Keeping browser open for 10 seconds...")
                time.sleep(10)
                self.driver.quit()
                self.logger.info("Browser closed")
