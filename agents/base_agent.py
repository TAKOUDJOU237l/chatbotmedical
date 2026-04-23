from groq import Groq
import os
from dotenv import load_dotenv

load_dotenv()

MESSAGE_REFUS = """❌ Désolé, je ne peux pas répondre à cette question.

Je suis un assistant médical spécialisé. Je réponds uniquement aux questions liées à :
- 🩺 Symptômes et diagnostics
- 💊 Médicaments et traitements
- 🚨 Urgences médicales
- 📋 Suivi médical et prévention

Veuillez poser une question médicale ou de santé."""


class BaseAgent:
    def __init__(self, name: str, system_prompt: str):
        self.name = name
        self.system_prompt = system_prompt
        self.client = Groq(api_key=os.getenv("GROQ_API_KEY"))
        self.model = "llama-3.3-70b-versatile"

    def get_system_prompt(self) -> str:
        return self.system_prompt

    def is_medical_question(self, message: str) -> bool:
        verification = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": """Tu es un filtre strict. 
                    Ton seul rôle est de déterminer si un message est lié à la médecine ou la santé.
                    Réponds UNIQUEMENT par OUI ou NON, rien d'autre.
                    
                    Est considéré comme médical : symptômes, maladies, médicaments, 
                    traitements, urgences, santé, anatomie, prévention, hygiène, 
                    hôpital, médecin, pharmacie, soins, douleurs, analyses médicales.
                    
                    N'est PAS médical : religion, politique, sport, technologie, 
                    histoire, cuisine, mathématiques, actualités, people, jeux vidéo,
                    musique, cinéma, animaux (sauf vétérinaire), tout autre sujet."""
                },
                {
                    "role": "user",
                    "content": f"Ce message est-il lié à la médecine ou la santé ? Message: '{message}'"
                }
            ],
            max_tokens=5,
            temperature=0
        )

        answer = verification.choices[0].message.content.strip().upper()
        return answer.startswith("OUI")

    def process(self, message: str, history: list = []) -> str:
        if not self.is_medical_question(message):
            return MESSAGE_REFUS

        messages = [{"role": "system", "content": self.system_prompt}]

        for msg in history:
            messages.append({
                "role": msg["role"],
                "content": msg["content"]
            })

        messages.append({"role": "user", "content": message})

        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            max_tokens=1024
        )

        return response.choices[0].message.content

    def can_handle(self, message: str) -> bool:
        return True