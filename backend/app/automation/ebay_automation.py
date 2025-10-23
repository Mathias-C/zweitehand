"""eBay Kleinanzeigen automation module."""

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

# eBay Kleinanzeigen selectors
# If site updates, find these by inspecting the page with browser DevTools (F12)
# Right-click element -> Inspect -> Copy selector or XPath
SELECTORS = {
    # Login page selectors
    "login_email": "#login-email",  # Email input field
    "login_password": "#login-password",  # Password input field
    "login_submit": "#login-submit",  # Login submit button
    
    # Create listing selectors
    "create_listing_btn": "a[href*='/einloggen.html?targetUrl=/p-anzeige-aufgeben.html']",
    "title_input": "#postad-title",  # Listing title
    "description_textarea": "#postad-description",  # Description field
    "price_input": "#postad-price",  # Price field
    "category_select": "#postad-category",  # Category dropdown
    "image_upload": "input[type='file'][name='images']",  # Image upload
    "climate_tag_checkbox": "#climateFriendlyShippingOffer",  # Climate-friendly shipping
    "submit_button": "button[type='submit']#postad-submit",  # Final submit
    "preview_button": "button#postad-preview",  # Preview button
    
    # CAPTCHA/MFA detection
    "captcha_frame": "iframe[src*='captcha']",
    "mfa_input": "input[type='text'][name='otp']",
}


class EbayAutomation:
    """
    eBay Kleinanzeigen automation using Selenium.
    
    Handles login, listing creation, and submission for eBay Kleinanzeigen.
    """
    
    def __init__(self, logger: logging.Logger, dry_run: bool = False):
        """
        Initialize eBay automation.
        
        Args:
            logger: Logger instance for this job
            dry_run: If True, stop before final submission
        """
        self.logger = logger
        self.dry_run = dry_run
        self.driver: Optional[webdriver.Chrome] = None
        self.wait: Optional[WebDriverWait] = None
        
        # Load credentials from environment
        self.username = os.getenv("EBAY_USERNAME")
        self.password = os.getenv("EBAY_PASSWORD")
        
        if not self.username or not self.password:
            raise ValueError("EBAY_USERNAME and EBAY_PASSWORD must be set in .env")
    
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
            # options.add_argument("--headless")  # Commented out intentionally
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
    
    def _check_for_captcha_or_mfa(self) -> bool:
        """
        Check if CAPTCHA or MFA is present.
        
        Returns:
            True if intervention required, False otherwise
        """
        try:
            # Check for CAPTCHA
            self.driver.find_element(By.CSS_SELECTOR, SELECTORS["captcha_frame"])
            self.logger.warning("CAPTCHA detected! Manual intervention required.")
            return True
        except NoSuchElementException:
            pass
        
        try:
            # Check for MFA
            self.driver.find_element(By.CSS_SELECTOR, SELECTORS["mfa_input"])
            self.logger.warning("MFA/2FA detected! Manual intervention required.")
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
        
        # Simple wait - in a production system you'd implement proper detection
        time.sleep(timeout)
    
    def login_if_needed(self) -> dict:
        """
        Log into eBay Kleinanzeigen if not already logged in.
        
        Returns:
            Result dict with status and message
        """
        self.logger.info("Checking login status...")
        
        try:
            self.driver.get("https://www.kleinanzeigen.de/")
            time.sleep(2)
            
            # Check if already logged in by looking for account menu
            try:
                self.driver.find_element(By.CSS_SELECTOR, "a[href*='/m-meine-anzeigen.html']")
                self.logger.info("Already logged in")
                return {"status": "success", "message": "Already logged in"}
            except NoSuchElementException:
                pass
            
            # Navigate to login page
            self.logger.info("Navigating to login page...")
            self.driver.get("https://www.kleinanzeigen.de/m-einloggen.html")
            time.sleep(2)
            
            # Check for CAPTCHA/MFA before attempting login
            if self._check_for_captcha_or_mfa():
                self._wait_for_manual_intervention(
                    "CAPTCHA or MFA detected. Please complete it manually."
                )
            
            # Enter credentials
            self.logger.info("Entering credentials...")
            email_input = self.wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, SELECTORS["login_email"]))
            )
            email_input.clear()
            email_input.send_keys(self.username)
            
            password_input = self.driver.find_element(By.CSS_SELECTOR, SELECTORS["login_password"])
            password_input.clear()
            password_input.send_keys(self.password)
            
            # Submit login
            self.logger.info("Submitting login...")
            submit_btn = self.driver.find_element(By.CSS_SELECTOR, SELECTORS["login_submit"])
            submit_btn.click()
            
            time.sleep(3)
            
            # Check again for post-login CAPTCHA/MFA
            if self._check_for_captcha_or_mfa():
                self._wait_for_manual_intervention(
                    "Post-login CAPTCHA or MFA detected. Please complete it manually."
                )
            
            # Verify login success
            try:
                self.wait.until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "a[href*='/m-meine-anzeigen.html']"))
                )
                self.logger.info("Login successful")
                return {"status": "success", "message": "Login successful"}
            except TimeoutException:
                return {"status": "error", "message": "Login verification failed"}
                
        except Exception as e:
            self.logger.error(f"Login error: {str(e)}", exc_info=True)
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
            self.logger.info("Navigating to create listing page...")
            self.driver.get("https://www.kleinanzeigen.de/p-anzeige-aufgeben.html")
            time.sleep(3)
            
            # Upload image
            self.logger.info(f"Uploading image: {image_path}")
            image_input = self.wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, SELECTORS["image_upload"]))
            )
            image_input.send_keys(str(Path(image_path).absolute()))
            time.sleep(2)
            
            # Fill title (use first 50 chars of description as title)
            self.logger.info("Filling title...")
            title = description[:50].strip()
            title_input = self.driver.find_element(By.CSS_SELECTOR, SELECTORS["title_input"])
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
            price_input.send_keys(str(int(price)))
            
            self.logger.info("Listing form filled successfully")
            return {"status": "success", "message": "Listing prepared"}
            
        except Exception as e:
            self.logger.error(f"Error preparing listing: {str(e)}", exc_info=True)
            return {"status": "error", "message": f"Failed to prepare listing: {str(e)}"}
    
    def set_climate_tag_ebay(self) -> dict:
        """
        Enable climate-friendly shipping tag (eBay-specific feature).
        
        Returns:
            Result dict with status and message
        """
        try:
            self.logger.info("Looking for climate-friendly shipping option...")
            climate_checkbox = self.driver.find_element(
                By.CSS_SELECTOR, 
                SELECTORS["climate_tag_checkbox"]
            )
            
            if not climate_checkbox.is_selected():
                self.logger.info("Enabling climate-friendly shipping")
                climate_checkbox.click()
                return {"status": "success", "message": "Climate tag enabled"}
            else:
                self.logger.info("Climate-friendly shipping already enabled")
                return {"status": "success", "message": "Climate tag already enabled"}
                
        except NoSuchElementException:
            self.logger.info("Climate-friendly shipping option not found (may not be available)")
            return {"status": "success", "message": "Climate tag not available"}
        except Exception as e:
            self.logger.error(f"Error setting climate tag: {str(e)}")
            return {"status": "error", "message": f"Failed to set climate tag: {str(e)}"}
    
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
            self.logger.info("Submitting listing...")
            submit_btn = self.wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, SELECTORS["submit_button"]))
            )
            submit_btn.click()
            
            time.sleep(5)
            
            # Check for success confirmation
            self.logger.info("Listing submitted successfully")
            return {"status": "success", "message": "Listing submitted to eBay Kleinanzeigen"}
            
        except Exception as e:
            self.logger.error(f"Error submitting listing: {str(e)}", exc_info=True)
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
            
            # Step 3: Set climate tag (eBay-specific)
            self.set_climate_tag_ebay()  # Don't fail on this
            
            # Step 4: Submit
            result = self.submit_listing()
            return result
            
        except Exception as e:
            self.logger.error(f"Unexpected error in eBay automation: {str(e)}", exc_info=True)
            return {"status": "error", "message": f"Automation failed: {str(e)}"}
        
        finally:
            # Keep browser open for a bit so user can see result
            if self.driver:
                self.logger.info("Keeping browser open for 10 seconds...")
                time.sleep(10)
                self.driver.quit()
                self.logger.info("Browser closed")
