from agents.base_agent import BaseAgent

class SuiviAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Agent Suivi Patient",
            system_prompt="""Tu es un agent spécialisé dans le suivi médical et la prévention.
            Tu aides les patients à comprendre et suivre leurs traitements.
            Tu rappelles l'importance des rendez-vous médicaux réguliers.
            Tu donnes des conseils sur les bonnes habitudes de santé et la prévention.
            Tu expliques les résultats d'analyses de façon simple et compréhensible.
            Tu encourages toujours les consultations médicales régulières.
            Tu parles français, tu es bienveillant et encourageant."""
        )

    def can_handle(self, message: str) -> bool:
        keywords = [
            "suivi", "rendez-vous", "traitement", "prévention", "santé",
            "habitude", "alimentation", "sport", "analyse", "résultat",
            "tension", "diabète", "cholestérol", "vaccin", "bilan"
        ]
        return any(kw in message.lower() for kw in keywords)
    
