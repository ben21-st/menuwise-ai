from cryptography.fernet import Fernet
import base64
from app.config import settings

class EncryptionService:
    def __init__(self):
        key = base64.b64decode(settings.ENCRYPTION_KEY)
        self.cipher = Fernet(key)
        self.pii_fields = ['customer_name', 'customer_phone', 'email', 'phone']
    
    def encrypt(self, plaintext: str) -> str:
        if not plaintext:
            return plaintext
        encrypted = self.cipher.encrypt(plaintext.encode())
        return base64.b64encode(encrypted).decode()
    
    def decrypt(self, ciphertext: str) -> str:
        if not ciphertext:
            return ciphertext
        encrypted = base64.b64decode(ciphertext)
        decrypted = self.cipher.decrypt(encrypted)
        return decrypted.decode()

encryption_service = EncryptionService()