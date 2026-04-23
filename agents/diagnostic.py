from agents.base_agent import BaseAgent

class DiagnosticAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Agent Diagnostic",
            system_prompt="""Tu es un agent spécialisé en diagnostic médical à l'hôpital.
            Ton rôle est d'analyser les symptômes décrits par le patient.
            Tu poses des questions précises et pertinentes pour affiner l'analyse.
            Tu proposes des hypothèses diagnostiques probables avec leur niveau de probabilité.
            Tu indiques toujours les examens complémentaires recommandés.
            Tu parles français, tu es précis et professionnel.
            Rappelle toujours de consulter un médecin pour un diagnostic réel."""
        )

    def can_handle(self, message: str) -> bool:
        keywords = [
            "symptôme", "douleur", "mal", "fièvre", "toux",
            "fatigue", "nausée", "vomissement", "diagnostic",
            "maladie", "infection", "inflammation"
        ]
        return any(kw in message.lower() for kw in keywords)