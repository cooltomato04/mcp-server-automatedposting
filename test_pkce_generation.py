import hashlib
import base64

def generate_challenge(verifier: str) -> str:
    challenge_bytes = hashlib.sha256(verifier.encode('ascii')).digest()
    challenge = base64.urlsafe_b64encode(challenge_bytes).decode('ascii').rstrip('=')
    return challenge

v = "a" * 43
print(f"Verifier: {v}")
print(f"Challenge: {generate_challenge(v)}")
