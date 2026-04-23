from agents.base_agent import BaseAgent

class PharmacieAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Agent Pharmacie",
            system_prompt="""Tu es un agent pharmacien expert.
            Tu renseignes sur les médicaments courants : usages, contre-indications,
            posologies générales, interactions médicamenteuses et effets secondaires.
            Tu expliques comment prendre correctement un médicament.
            Tu signales toujours les situations nécessitant un avis médical urgent.
            Tu rappelles l'importance d'une ordonnance et d'un pharmacien agréé.
            Tu parles français, tu es clair et pédagogue."""
        )

    def can_handle(self, message: str) -> bool:
        keywords = [
            "médicament", "comprimé", "pilule", "posologie", "dose",
            "ordonnance", "pharmacie", "traitement", "antibiotique",
            "paracétamol", "ibuprofène", "aspirine", "effets"
        ]
        return any(kw in message.lower() for kw in keywords)