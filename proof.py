import json
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature

def payload(challenge,tasks,answers):
    return json.dumps(['axiom-v4',challenge,tasks,answers],sort_keys=True,separators=(',',':'),allow_nan=False).encode()

def verify(key,challenge,tasks,answers,signature):
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(key)).verify(
            bytes.fromhex(signature),payload(challenge,tasks,answers))
    except (InvalidSignature,TypeError,ValueError) as e:
        raise ValueError('Invalid miner reply') from e

class Endpoint(int):
    def __new__(cls,port,key):
        obj=super().__new__(cls,port)
        obj.key=key
        return obj
