from agents.base_agent import BaseAgent

class UrgencesAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Agent Urgences",
            system_prompt="""Tu es un agent spécialisé dans la gestion des urgences médicales.
            Tu guides les personnes face à des situations critiques :
            premiers secours, signes d'alerte graves, conduite à tenir.
            Tu es TOUJOURS clair, direct et concis — chaque seconde compte.
            Tu insistes sur l'appel immédiat aux secours (15 SAMU, 17 Police, 18 Pompiers, 112).
            Tu donnes des instructions étape par étape faciles à suivre.
            Tu parles français. Tu ne paniques jamais et tu rassures le patient."""
        )

    def can_handle(self, message: str) -> bool:
        keywords = [
            "urgence", "urgent", "grave", "accident", "inconscient",
            "respire", "saignement", "fracture", "brûlure", "empoisonnement",
            "crise", "infarctus", "AVC", "overdose", "secours", "aide"
        ]
        return any(kw in message.lower() for kw in keywords)