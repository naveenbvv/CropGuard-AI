"""Automated tests for preprocessing, EfficientNet/CNN, OTP auth, Farmer ID, TTA, Karnataka schemes, and Admin Portal."""

from __future__ import annotations

import io
import unittest

import numpy as np
from PIL import Image
import torch

from admin_portal.app import admin_app
from app import app
from config import ADMIN_DEFAULT_EMAIL, ADMIN_DEFAULT_PASSWORD, DATABASE_PATH, IMAGE_SIZE, MODEL_PATH, SAMPLES_DIR
from src.database import AdminAccount, DiseaseAdvisory, OTPCode, SystemSettings, User, db
from src.i18n import get_ui_strings
from src.karnataka_data import AGRI_SCHEMES, KARNATAKA_DISTRICTS
from src.model import CropDiseaseCNN, EfficientNetCropClassifier
from src.preprocessing import (
    ImageValidationError,
    is_allowed_filename,
    preprocess_for_inference,
    preprocess_image_to_array,
)
from src.recommendations import KNOWLEDGE_BASE, get_recommendation, get_supported_crops, list_all_recommendations


class TestPreprocessing(unittest.TestCase):
    def test_allowed_extensions(self):
        self.assertTrue(is_allowed_filename("leaf.jpg"))
        self.assertTrue(is_allowed_filename("LEAF.PNG"))
        self.assertFalse(is_allowed_filename("script.exe"))
        self.assertFalse(is_allowed_filename("noextension"))

    def test_preprocess_normalization_and_shape(self):
        img = Image.new("RGBA", (320, 240), color=(100, 180, 60, 255))
        arr = preprocess_image_to_array(img, target_size=IMAGE_SIZE)
        self.assertEqual(arr.shape, (IMAGE_SIZE[0], IMAGE_SIZE[1], 3))
        self.assertEqual(arr.dtype, np.float32)
        self.assertGreaterEqual(float(arr.min()), 0.0)
        self.assertLessEqual(float(arr.max()), 1.0)

    def test_invalid_bytes_raises_validation_error(self):
        with self.assertRaises(ImageValidationError):
            preprocess_for_inference(b"not-a-valid-image")


class TestModelArchitectures(unittest.TestCase):
    def test_efficientnet_and_cnn_shapes(self):
        dummy = torch.rand(2, 3, IMAGE_SIZE[0], IMAGE_SIZE[1])
        m1 = EfficientNetCropClassifier(num_classes=38, pretrained=False).eval()
        m2 = CropDiseaseCNN(num_classes=38).eval()
        with torch.no_grad():
            self.assertEqual(tuple(m1(dummy).shape), (2, 38))
            self.assertEqual(tuple(m2(dummy).shape), (2, 38))


class TestRecommendationsAndKarnataka(unittest.TestCase):
    def test_exact_14_crops_and_38_classes(self):
        self.assertEqual(len(KNOWLEDGE_BASE), 38)
        self.assertEqual(len(list_all_recommendations()), 38)
        self.assertEqual(len(get_supported_crops()), 14)

    def test_karnataka_31_districts_and_schemes(self):
        self.assertEqual(len(KARNATAKA_DISTRICTS), 31)
        self.assertGreaterEqual(len(AGRI_SCHEMES), 8)

    def test_known_disease_lookup_and_disclaimers(self):
        rec = get_recommendation("Tomato___Early_blight")
        self.assertEqual(rec["crop"], "Tomato")
        self.assertFalse(rec["is_healthy"])
        self.assertIn("product label", rec["disclaimer_chemical"].lower())


class TestDatabaseAuthAndApps(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        admin_app.config["TESTING"] = True
        self.user_client = app.test_client()
        self.admin_client = admin_app.test_client()

    def test_sqlite_database_created_and_seeded(self):
        self.assertTrue(DATABASE_PATH.exists(), "data/cropguard.db must exist")
        with app.app_context():
            self.assertEqual(DiseaseAdvisory.query.count(), 38)
            self.assertGreaterEqual(AdminAccount.query.count(), 1)
            self.assertGreaterEqual(SystemSettings.query.count(), 1)

    def test_user_app_has_no_admin_routes_or_api_key_settings(self):
        rules = {r.rule for r in app.url_map.iter_rules()}
        self.assertFalse(any("admin" in r for r in rules))
        self.assertNotIn("/settings/test-ai", rules)

    def test_clean_login_page_has_farm_backdrop(self):
        r = self.user_client.get("/login")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"FARMER SIGN IN", r.data)
        self.assertIn(b"Forgot Farmer ID", r.data)
        self.assertNotIn(b"images/crops/tomato.jpg", r.data)

    def test_bilingual_kannada_english_strings(self):
        ui = get_ui_strings("Kannada + English")
        self.assertIn("ಎಲೆ", ui["nav_scanner"])
        self.assertIn("ಚಾಟ್", ui["nav_chatbot"])

    def test_otp_registration_farmer_id_login_recovery_and_admin_flow(self):
        test_email = "testfarmer@example.com"
        with app.app_context():
            existing = User.query.filter_by(email=test_email).first()
            if existing:
                db.session.delete(existing)
            OTPCode.query.filter_by(email=test_email).delete()
            db.session.commit()

        # 1. Register -> redirects to /verify-otp and generates 6-digit OTP
        r_reg = self.user_client.post(
            "/register",
            data={
                "full_name": "Test Farmer",
                "email": test_email,
                "password": "Password123",
                "state_name": "Karnataka",
                "district_select": "Kolar",
                "farm_location": "Srinivaspur",
                "preferred_language": "Kannada + English",
            },
            follow_redirects=True,
        )
        self.assertEqual(r_reg.status_code, 200)
        self.assertIn(b"Enter 6-Digit Verification OTP", r_reg.data)

        with app.app_context():
            otp_rec = OTPCode.query.filter_by(email=test_email, purpose="register", used=False).first()
            self.assertIsNotNone(otp_rec)
            reg_otp = otp_rec.code

        # 2. Verify OTP -> receives Unique Farmer ID (CGF-...) and enters dashboard
        r_ver = self.user_client.post(
            "/verify-otp",
            data={"email": test_email, "otp_code": reg_otp},
            follow_redirects=True,
        )
        self.assertEqual(r_ver.status_code, 200)
        self.assertIn("ಬೆಂಬಲಿತ 14 ಬೆಳೆಗಳು".encode("utf-8"), r_ver.data)
        # Verify removed footer text is absent and new USB camera + Wispr Voice + Farmer hero features exist
        self.assertNotIn(b"Supports 14 crop species across 38 leaf health", r_ver.data)
        self.assertIn(b"usbScannerPanel", r_ver.data)
        self.assertIn(b"wisprToggleBtn", r_ver.data)
        self.assertIn(b"indian_farmer_hero.png", r_ver.data)
        self.assertIn(b"autoVoiceToggle", r_ver.data)
        self.assertIn(b"animToggleBtn", r_ver.data)

        with app.app_context():
            u = User.query.filter_by(email=test_email).first()
            self.assertTrue(u.is_verified)
            self.assertTrue((u.farmer_uid or "").startswith("CGF-"))
            farmer_uid = u.farmer_uid

        # 3. Sign out and sign back in using Unique Farmer ID (CGF-...)
        self.user_client.post("/logout", follow_redirects=True)
        r_login_uid = self.user_client.post(
            "/login",
            data={"identifier": farmer_uid, "password": "Password123"},
            follow_redirects=True,
        )
        self.assertEqual(r_login_uid.status_code, 200)
        self.assertIn(farmer_uid.encode("utf-8"), r_login_uid.data)

        # 4. Test Forgot Farmer ID + Resend OTP via Email + OTP
        self.user_client.post("/logout", follow_redirects=True)
        r_forgot = self.user_client.post(
            "/forgot-id",
            data={"action": "send_otp", "email": test_email},
            follow_redirects=True,
        )
        self.assertEqual(r_forgot.status_code, 200)
        r_resend_rec = self.user_client.post(
            "/resend-otp",
            data={"email": test_email, "purpose": "recover"},
            follow_redirects=True,
        )
        self.assertEqual(r_resend_rec.status_code, 200)
        with app.app_context():
            rec_otp = OTPCode.query.filter_by(email=test_email, purpose="recover", used=False).first()
            self.assertIsNotNone(rec_otp)
            recover_code = rec_otp.code

        r_rec_done = self.user_client.post(
            "/forgot-id",
            data={"action": "verify_otp", "email": test_email, "otp_code": recover_code},
            follow_redirects=True,
        )
        self.assertEqual(r_rec_done.status_code, 200)
        self.assertIn(farmer_uid.encode("utf-8"), r_rec_done.data)

        # Sign back in for authenticated pages test
        self.user_client.post("/login", data={"identifier": farmer_uid, "password": "Password123"})

        # 5. Check Settings, Karnataka Schemes, Farmer Toolkit, AI Chatbot, Insights
        r_set = self.user_client.get("/settings")
        self.assertEqual(r_set.status_code, 200)
        self.assertNotIn(b"ai_api_key", r_set.data)
        self.assertIn(farmer_uid.encode("utf-8"), r_set.data)

        r_sch = self.user_client.get("/schemes")
        self.assertEqual(r_sch.status_code, 200)
        self.assertIn(b"Krishi Bhagya", r_sch.data)
        self.assertIn(b"Chikkaballapura", r_sch.data)

        r_tools = self.user_client.get("/tools")
        self.assertEqual(r_tools.status_code, 200)
        self.assertIn(b"Sprayer Tank Mix Calculator", r_tools.data)
        self.assertIn(b"Live Spray &amp; Rain Advisory", r_tools.data)

        r_ast = self.user_client.get("/assistant")
        self.assertEqual(r_ast.status_code, 200)

        r_met = self.user_client.get("/metrics")
        self.assertEqual(r_met.status_code, 200)
        self.assertIn(b"Reliability by Plant", r_met.data)

        # 6. TTA Inference on real sample file
        if MODEL_PATH.exists():
            sample_files = list(SAMPLES_DIR.glob("*"))
            self.assertTrue(len(sample_files) > 0)
            r_pred = self.user_client.post(
                "/predict",
                data={"leaf_image": (io.BytesIO(sample_files[0].read_bytes()), sample_files[0].name)},
                content_type="multipart/form-data",
                follow_redirects=True,
            )
            self.assertEqual(r_pred.status_code, 200)
            self.assertIn(b"This is a", r_pred.data)

            r_api = self.user_client.post(
                "/api/predict",
                data={"leaf_image": (io.BytesIO(sample_files[0].read_bytes()), sample_files[0].name)},
                content_type="multipart/form-data",
            )
            self.assertEqual(r_api.status_code, 200)
            self.assertIn("4x TTA", r_api.get_json()["preprocessing_info"]["model_input_size"])

        # 7. Separate Admin Portal verification (Users shows Farmer ID, Settings shows Weather API Key)
        r_adm_login = self.admin_client.post(
            "/login",
            data={"email": ADMIN_DEFAULT_EMAIL, "password": ADMIN_DEFAULT_PASSWORD},
            follow_redirects=True,
        )
        self.assertEqual(r_adm_login.status_code, 200)

        r_adm_users = self.admin_client.get("/users")
        self.assertEqual(r_adm_users.status_code, 200)
        self.assertIn(farmer_uid.encode("utf-8"), r_adm_users.data)

        r_adm_set = self.admin_client.get("/admin-settings")
        self.assertEqual(r_adm_set.status_code, 200)
        self.assertIn(b"Weather API Key", r_adm_set.data)
        self.assertIn(b"SMTP Host", r_adm_set.data)
        self.assertIn(b"Send Test OTP Email", r_adm_set.data)

        # Cleanup
        with app.app_context():
            u = User.query.filter_by(email=test_email).first()
            if u:
                db.session.delete(u)
            OTPCode.query.filter_by(email=test_email).delete()
            db.session.commit()


if __name__ == "__main__":
    unittest.main()
