"""
Optional AI Module — Phase 12

Provider-independent AI integration for NOC assistance.
Core monitoring MUST work when AI is disabled.

Features:
- Explain network failures
- Summarize incidents
- Correlate events
- Recommend troubleshooting steps
- Analyze traffic anomalies
- Generate daily NOC summaries
- Answer natural-language questions about network status

Safety:
- AI recommendations distinguish facts from hypotheses
- AI never autonomously executes disruptive operations
- Explicit human authorization required for any action
- Disabled by default
"""

from typing import Optional, Dict, Any, List, Literal, AsyncGenerator
from datetime import datetime, timedelta
from uuid import UUID, uuid4
from dataclasses import dataclass, field
from enum import Enum
from abc import ABC, abstractmethod
import asyncio
import json
import logging
import os

logger = logging.getLogger(__name__)


class AIProviderType(str, Enum):
    """Supported AI providers."""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    OLLAMA = "ollama"
    AZURE_OPENAI = "azure_openai"
    CUSTOM = "custom"


class AIResponseType(str, Enum):
    """Types of AI responses."""
    EXPLANATION = "explanation"
    SUMMARY = "summary"
    CORRELATION = "correlation"
    RECOMMENDATION = "recommendation"
    ANOMALY_ANALYSIS = "anomaly_analysis"
    DAILY_SUMMARY = "daily_summary"
    QA = "qa"


class ConfidenceLevel(str, Enum):
    """Confidence levels for AI responses."""
    HIGH = "high"       # > 0.8
    MEDIUM = "medium"   # 0.5 - 0.8
    LOW = "low"         # 0.3 - 0.5
    SPECULATIVE = "speculative"  # < 0.3


@dataclass
class AIResponse:
    """Structured AI response with safety metadata."""
    response_type: AIResponseType
    content: str
    confidence: ConfidenceLevel
    confidence_score: float  # 0.0 - 1.0
    is_fact: bool = False           # True if verifiable fact
    is_hypothesis: bool = False     # True if hypothesis/speculation
    evidence: List[str] = field(default_factory=list)  # Supporting evidence
    limitations: List[str] = field(default_factory=list)  # Known limitations
    requires_human_verification: bool = True
    recommended_actions: List[str] = field(default_factory=list)  # Suggested next steps
    metadata: Dict[str, Any] = field(default_factory=dict)
    generated_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "response_type": self.response_type.value,
            "content": self.content,
            "confidence": self.confidence.value,
            "confidence_score": self.confidence_score,
            "is_fact": self.is_fact,
            "is_hypothesis": self.is_hypothesis,
            "evidence": self.evidence,
            "limitations": self.limitations,
            "requires_human_verification": self.requires_human_verification,
            "recommended_actions": self.recommended_actions,
            "metadata": self.metadata,
            "generated_at": self.generated_at.isoformat(),
        }


@dataclass
class AIProviderConfig:
    """Configuration for an AI provider."""
    provider_type: AIProviderType
    api_key: Optional[str] = None
    api_base: Optional[str] = None
    model: str = ""
    temperature: float = 0.3
    max_tokens: int = 2000
    timeout_seconds: int = 30
    extra_params: Dict[str, Any] = field(default_factory=dict)
    enabled: bool = True


# ─── Abstract Provider Interface ────────────────────────────────────────

class AIProvider(ABC):
    """Abstract base class for AI providers."""

    def __init__(self, config: AIProviderConfig):
        self.config = config
        self._client = None

    @abstractmethod
    async def initialize(self) -> bool:
        """Initialize the provider (create client, validate credentials)."""
        pass

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> str:
        """Generate a response from the model."""
        pass

    @abstractmethod
    async def stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """Stream a response from the model."""
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if provider is healthy."""
        pass

    @property
    @abstractmethod
    def provider_type(self) -> AIProviderType:
        pass

    @property
    def is_available(self) -> bool:
        return self.config.enabled and self._client is not None


# ─── OpenAI Provider ────────────────────────────────────────────────────

class OpenAIProvider(AIProvider):
    """OpenAI API provider."""

    def __init__(self, config: AIProviderConfig):
        super().__init__(config)
        self.provider_type = AIProviderType.OPENAI

    async def initialize(self) -> bool:
        try:
            import openai
            self._client = openai.AsyncOpenAI(
                api_key=self.config.api_key or os.getenv("OPENAI_API_KEY"),
                base_url=self.config.api_base,
                timeout=self.config.timeout_seconds,
            )
            # Test connection
            await self._client.models.list()
            return True
        except Exception as e:
            logger.error(f"OpenAI initialization failed: {e}")
            return False

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> str:
        if not self._client:
            raise RuntimeError("OpenAI provider not initialized")
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        response = await self._client.chat.completions.create(
            model=self.config.model or "gpt-4o-mini",
            messages=messages,
            temperature=temperature or self.config.temperature,
            max_tokens=max_tokens or self.config.max_tokens,
            **kwargs
        )
        return response.choices[0].message.content or ""

    async def stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        if not self._client:
            raise RuntimeError("OpenAI provider not initialized")
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        stream = await self._client.chat.completions.create(
            model=self.config.model or "gpt-4o-mini",
            messages=messages,
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens,
            stream=True,
            **kwargs
        )
        
        async for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    async def health_check(self) -> bool:
        try:
            if not self._client:
                return False
            await self._client.models.list()
            return True
        except Exception:
            return False


# ─── Anthropic Provider ────────────────────────────────────────────────

class AnthropicProvider(AIProvider):
    """Anthropic Claude API provider."""

    def __init__(self, config: AIProviderConfig):
        super().__init__(config)
        self.provider_type = AIProviderType.ANTHROPIC

    async def initialize(self) -> bool:
        try:
            import anthropic
            self._client = anthropic.AsyncAnthropic(
                api_key=self.config.api_key or os.getenv("ANTHROPIC_API_KEY"),
                base_url=self.config.api_base,
                timeout=self.config.timeout_seconds,
            )
            return True
        except Exception as e:
            logger.error(f"Anthropic initialization failed: {e}")
            return False

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> str:
        if not self._client:
            raise RuntimeError("Anthropic provider not initialized")
        
        messages = [{"role": "user", "content": prompt}]
        
        response = await self._client.messages.create(
            model=self.config.model or "claude-3-haiku-20240307",
            max_tokens=max_tokens or self.config.max_tokens,
            temperature=temperature or self.config.temperature,
            system=system_prompt,
            messages=messages,
            **kwargs
        )
        return response.content[0].text if response.content else ""

    async def stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        if not self._client:
            raise RuntimeError("Anthropic provider not initialized")
        
        # Streaming not fully implemented for brevity
        result = await self.generate(prompt, system_prompt)
        yield result

    async def health_check(self) -> bool:
        return self._client is not None


# ─── Ollama Provider (Local) ──────────────────────────────────────────

class OllamaProvider(AIProvider):
    """Ollama local model provider."""

    def __init__(self, config: AIProviderConfig):
        super().__init__(config)
        self.provider_type = AIProviderType.OLLAMA
        self._base_url = config.api_base or "http://localhost:11434"

    async def initialize(self) -> bool:
        try:
            import aiohttp
            self._session = aiohttp.ClientSession()
            async with self._session.get(f"{self._base_url}/api/tags") as resp:
                if resp.status == 200:
                    models = await resp.json()
                    # Check if configured model exists
                    model_names = [m["name"] for m in models.get("models", [])]
                    if self.config.model and self.config.model not in model_names:
                        logger.warning(f"Model {self.config.model} not found in Ollama. Available: {model_names}")
                    return True
            return False
        except Exception as e:
            logger.error(f"Ollama initialization failed: {e}")
            return False

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> str:
        if not hasattr(self, '_session'):
            raise RuntimeError("Ollama provider not initialized")
        
        payload = {
            "model": self.config.model or "llama3",
            "prompt": prompt,
            "system": system_prompt,
            "temperature": temperature or self.config.temperature,
            "num_predict": max_tokens or self.config.max_tokens,
            "stream": False,
        }
        
        async with self._session.post(
            f"{self._base_url}/api/generate",
            json=payload,
            timeout=aiohttp.ClientTimeout(total=self.config.timeout_seconds),
        ) as resp:
            if resp.status != 200:
                error = await resp.text()
                raise RuntimeError(f"Ollama API error: {error}")
            result = await resp.json()
            return result.get("response", "")

    async def stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        # Streaming implementation would go here
        result = await self.generate(prompt, system_prompt)
        yield result

    async def health_check(self) -> bool:
        try:
            if not hasattr(self, '_session'):
                return False
            async with self._session.get(f"{self._base_url}/api/tags") as resp:
                return resp.status == 200
        except Exception:
            return False

    async def close(self):
        if hasattr(self, '_session'):
            await self._session.close()


# ─── AI Engine (Orchestrator) ──────────────────────────────────────────

class AIEngine:
    """
    Central AI orchestration engine.
    
    Manages multiple providers, routes requests, enforces safety policies.
    """

    def __init__(self, organization_id: UUID):
        self.organization_id = organization_id
        
        # Provider registry
        self._providers: Dict[AIProviderType, AIProvider] = {}
        self._default_provider: Optional[AIProviderType] = None
        
        # Safety settings
        self._enabled = False  # Disabled by default
        self._require_human_approval = True
        self._max_confidence_threshold = 0.3  # Minimum confidence for auto-suggestions
        
        # Request tracking
        self._request_history: List[Dict] = []
        self._max_history = 1000

    def enable(self) -> None:
        """Enable AI functionality."""
        self._enabled = True
        logger.info(f"AI Engine enabled for organization {self.organization_id}")

    def disable(self) -> None:
        """Disable AI functionality."""
        self._enabled = False
        logger.info(f"AI Engine disabled for organization {self.organization_id}")

    def is_enabled(self) -> bool:
        return self._enabled

    def register_provider(self, provider: AIProvider) -> bool:
        """Register an AI provider."""
        if not provider.is_available:
            logger.warning(f"Provider {provider.provider_type} not available")
            return False
        
        self._providers[provider.provider_type] = provider
        
        if self._default_provider is None:
            self._default_provider = provider.provider_type
        
        logger.info(f"Registered AI provider: {provider.provider_type}")
        return True

    def set_default_provider(self, provider_type: AIProviderType) -> bool:
        if provider_type in self._providers:
            self._default_provider = provider_type
            return True
        return False

    def set_safety_config(
        self,
        require_human_approval: bool = True,
        max_confidence_threshold: float = 0.3,
    ) -> None:
        self._require_human_approval = require_human_approval
        self._max_confidence_threshold = max_confidence_threshold

    async def initialize_all(self) -> Dict[AIProviderType, bool]:
        """Initialize all registered providers."""
        results = {}
        for ptype, provider in self._providers.items():
            try:
                results[ptype] = await provider.initialize()
            except Exception as e:
                logger.error(f"Failed to initialize {ptype}: {e}")
                results[ptype] = False
        return results

    def get_available_providers(self) -> List[AIProviderType]:
        return [ptype for ptype, p in self._providers.items() if p.is_available]

    # ─── Core AI Functions ────────────────────────────────────────────

    async def explain_failure(
        self,
        incident,
        device_info: Dict[str, Any],
        metrics_snapshot: Dict[str, Any],
        topology_context: Optional[Dict] = None,
    ) -> AIResponse:
        """Explain a network failure in natural language."""
        if not self._enabled:
            raise RuntimeError("AI Engine is disabled")
        
        system_prompt = """You are a senior network engineer assisting with incident analysis.
        Explain network failures clearly, distinguishing between:
        - Verifiable facts (observed metrics, logs, alerts)
        - Hypotheses (possible causes, correlations)
        - Speculation (unverified possibilities)
        
        Always:
        - Cite specific evidence (metrics, logs, timestamps)
        - Mark hypotheses clearly with confidence levels
        - Recommend specific verification steps
        - Never present hypothesis as confirmed fact
        - Never recommend destructive actions without explicit human authorization"""
        
        prompt = f"""Analyze this network incident:

INCIDENT:
- Title: {incident.title}
- Severity: {incident.severity}
- Status: {incident.status}
- Device: {incident.device_id}
- Description: {incident.description}
- Started: {incident.created_at}
- Related alerts: {len(getattr(incident, 'related_alert_ids', []))}

DEVICE INFO:
{json.dumps(device_info, indent=2)}

METRICS SNAPSHOT:
{json.dumps(metrics_snapshot, indent=2)}

TOPOLOGY CONTEXT:
{json.dumps(topology_context, indent=2) if topology_context else 'Not provided'}

Provide:
1. Summary of what happened (facts only)
2. Most likely causes (hypotheses with confidence)
3. Recommended verification steps
4. Any immediate mitigation (non-destructive only)"""

        return await self._call_ai(
            prompt=prompt,
            system_prompt=system_prompt,
            response_type=AIResponseType.EXPLANATION,
        )

    async def summarize_incident(self, incident, related_events: List = None) -> AIResponse:
        """Generate a concise incident summary."""
        if not self._enabled:
            raise RuntimeError("AI Engine is disabled")
        
        system_prompt = """Summarize the incident concisely for NOC handoff.
        Include: what happened, when, impact, current status, next steps.
        Distinguish facts from hypotheses."""
        
        events_summary = ""
        if related_events:
            events_summary = f"\nRELATED EVENTS:\n{json.dumps([e.to_dict() if hasattr(e, 'to_dict') else str(e) for e in related_events], indent=2)}"
        
        prompt = f"""Summarize this incident for NOC handoff:

INCIDENT:
- ID: {incident.id}
- Title: {incident.title}
- Severity: {incident.severity}
- Status: {incident.status}
- Device: {incident.device_id}
- Description: {incident.description}
- Created: {incident.created_at}
- Acknowledged: {incident.acknowledged_at}
- Resolved: {incident.resolved_at}
- Probable cause: {incident.probable_cause}
- Root cause hypothesis: {getattr(incident, 'root_cause_hypothesis', 'None')}
- Hypothesis confidence: {getattr(incident, 'hypothesis_confidence', 'N/A')}
- Resolution notes: {incident.resolution_notes}
{events_summary}

Provide a concise summary suitable for shift handoff."""

        return await self._call_ai(
            prompt=prompt,
            system_prompt=system_prompt,
            response_type=AIResponseType.SUMMARY,
        )

    async def correlate_events(
        self,
        new_alert,
        existing_alerts: List,
        topology_context: Optional[Dict] = None,
    ) -> AIResponse:
        """Correlate a new alert with existing alerts."""
        if not self._enabled:
            raise RuntimeError("AI Engine is disabled")
        
        system_prompt = """Analyze alert correlation for incident management.
        Identify if alerts are related (same root cause) or independent.
        Consider topology, timing, and alert types.
        Provide confidence levels for correlations."""
        
        prompt = f"""Correlate this new alert with existing alerts:

NEW ALERT:
- Type: {new_alert.alert_type}
- Severity: {new_alert.severity}
- Device: {new_alert.device_id}
- Title: {new_alert.title}
- Started: {new_alert.started_at}
- Value: {new_alert.value} {new_alert.unit} (threshold: {new_alert.threshold})

EXISTING ALERTS ({len(existing_alerts)}):
{json.dumps([{
    'type': a.alert_type,
    'severity': str(a.severity),
    'device': str(a.device_id),
    'title': a.title,
    'started': str(a.started_at),
    'incident_id': str(a.incident_id) if a.incident_id else None
} for a in existing_alerts], indent=2)}

TOPOLOGY:
{json.dumps(topology_context, indent=2) if topology_context else 'Not provided'}

Analyze:
1. Is this alert related to existing alerts? (same root cause?)
2. If related, which incident should it join?
3. If independent, should it create a new incident?
4. Confidence level for each assessment"""

        return await self._call_ai(
            prompt=prompt,
            system_prompt=system_prompt,
            response_type=AIResponseType.CORRELATION,
        )

    async def recommend_troubleshooting(
        self,
        incident,
        device_info: Dict,
        available_tools: List[str] = None,
    ) -> AIResponse:
        """Recommend troubleshooting steps for an incident."""
        if not self._enabled:
            raise RuntimeError("AI Engine is disabled")
        
        system_prompt = """Recommend specific, actionable troubleshooting steps.
        Prioritize: non-destructive verification → safe diagnostics → controlled actions.
        Always require human authorization for any configuration changes.
        Distinguish: safe to run anytime / requires approval / emergency only."""
        
        prompt = f"""Recommend troubleshooting steps for:

INCIDENT:
- Title: {incident.title}
- Severity: {incident.severity}
- Device: {incident.device_id}
- Probable cause: {incident.probable_cause}
- Root cause hypothesis: {getattr(incident, 'root_cause_hypothesis', 'None')}
- Current status: {incident.status}

DEVICE INFO:
{json.dumps(device_info, indent=2)}

AVAILABLE TOOLS: {available_tools or ['ping', 'traceroute', 'snmpwalk', 'ssh', 'routeros_api', 'show_logs', 'show_interfaces', 'show_cpu', 'show_memory']}

Provide prioritized steps:
1. Immediate verification (safe, read-only)
2. Diagnostic commands (read-only)
3. Controlled actions (require explicit approval)
4. Escalation criteria"""

        return await self._call_ai(
            prompt=prompt,
            system_prompt=system_prompt,
            response_type=AIResponseType.RECOMMENDATION,
        )

    async def analyze_traffic_anomaly(
        self,
        device_id: UUID,
        interface: str,
        baseline: Dict,
        current: Dict,
        time_window: str = "1 hour",
    ) -> AIResponse:
        """Analyze traffic anomaly on an interface."""
        if not self._enabled:
            raise RuntimeError("AI Engine is disabled")
        
        system_prompt = """Analyze network traffic anomaly.
        Compare current metrics against baseline.
        Identify: type of anomaly (volume, pattern, protocol), likely causes, recommended investigation.
        Flag: DDoS, scan, misconfiguration, hardware failure, legitimate surge."""
        
        prompt = f"""Analyze traffic anomaly:

DEVICE: {device_id}
INTERFACE: {interface}
TIME WINDOW: {time_window}

BASELINE (normal):
{json.dumps(baseline, indent=2)}

CURRENT (anomalous):
{json.dumps(current, indent=2)}

Analyze:
1. Type of anomaly (volume spike, pattern change, new protocol, errors)
2. Magnitude of deviation
3. Most likely causes (with confidence)
4. Recommended investigation steps
5. Potential impact if not addressed"""

        return await self._call_ai(
            prompt=prompt,
            system_prompt=system_prompt,
            response_type=AIResponseType.ANOMALY_ANALYSIS,
        )

    async def generate_daily_summary(
        self,
        date: datetime,
        incidents: List,
        metrics_summary: Dict,
        topology_changes: List = None,
    ) -> AIResponse:
        """Generate daily NOC summary."""
        if not self._enabled:
            raise RuntimeError("AI Engine is disabled")
        
        system_prompt = """Generate a concise daily NOC summary for shift handoff.
        Include: key incidents, trends, upcoming maintenance, action items.
        Be concise but complete. Highlight items requiring attention."""
        
        prompt = f"""Generate daily NOC summary for {date.strftime('%Y-%m-%d')}:

INCIDENTS ({len(incidents)}):
{json.dumps([{
    'id': str(i.id),
    'title': i.title,
    'severity': str(i.severity),
    'status': str(i.status),
    'device': str(i.device_id) if i.device_id else None,
} for i in incidents], indent=2)}

METRICS SUMMARY:
{json.dumps(metrics_summary, indent=2)}

TOPOLOGY CHANGES:
{json.dumps(topology_changes, indent=2) if topology_changes else 'None'}

Generate structured daily summary for NOC handoff."""

        return await self._call_ai(
            prompt=prompt,
            system_prompt=system_prompt,
            response_type=AIResponseType.DAILY_SUMMARY,
        )

    async def answer_question(
        self,
        question: str,
        context: Dict[str, Any] = None,
    ) -> AIResponse:
        """Answer natural language question about network status."""
        if not self._enabled:
            raise RuntimeError("AI Engine is disabled")
        
        system_prompt = """Answer questions about network status using available data.
        Be precise. If you don't know, say so. Distinguish facts from estimates.
        Never make up data. Cite sources when possible."""
        
        prompt = f"""Question: {question}

CONTEXT:
{json.dumps(context, indent=2) if context else 'No additional context provided'}

Answer the question based on available information. If information is insufficient, state what additional data would be needed."""

        return await self._call_ai(
            prompt=prompt,
            system_prompt=system_prompt,
            response_type=AIResponseType.QA,
        )

    # ─── Internal Methods ──────────────────────────────────────────────

    async def _call_ai(
        self,
        prompt: str,
        system_prompt: Optional[str],
        response_type: AIResponseType,
    ) -> AIResponse:
        """Call the default AI provider and parse response."""
        if not self._enabled:
            raise RuntimeError("AI Engine is disabled")
        
        if not self._default_provider or self._default_provider not in self._providers:
            raise RuntimeError("No default AI provider configured")
        
        provider = self._providers[self._default_provider]
        
        try:
            response_text = await provider.generate(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=0.3,
                max_tokens=2000,
            )
        except Exception as e:
            logger.error(f"AI provider error: {e}")
            raise RuntimeError(f"AI generation failed: {e}")
        
        # Parse structured response (in production, would use structured output)
        # For now, create a basic response
        response = AIResponse(
            response_type=response_type,
            content=response_text,
            confidence=ConfidenceLevel.MEDIUM,
            confidence_score=0.7,
            is_fact=False,
            is_hypothesis=True,
            evidence=["AI-generated analysis based on provided data"],
            limitations=["Analysis based on provided data only", "No real-time verification performed"],
            requires_human_verification=True,
            recommended_actions=[
                "Verify findings with live data",
                "Cross-reference with topology",
                "Confirm with on-site engineer if critical",
            ],
            metadata={"provider": self._default_provider.value},
        )
        
        # Track request
        self._request_history.append({
            "timestamp": datetime.utcnow().isoformat(),
            "type": response_type.value,
            "provider": self._default_provider.value,
        })
        if len(self._request_history) > self._max_history:
            self._request_history.pop(0)
        
        return response

    # ─── Provider Management ──────────────────────────────────────────

    def add_openai_provider(
        self,
        api_key: str,
        model: str = "gpt-4o-mini",
        **kwargs
    ) -> bool:
        config = AIProviderConfig(
            provider_type=AIProviderType.OPENAI,
            api_key=api_key,
            model=model,
            **kwargs
        )
        provider = OpenAIProvider(config)
        return self.register_provider(provider)

    def add_anthropic_provider(
        self,
        api_key: str,
        model: str = "claude-3-haiku-20240307",
        **kwargs
    ) -> bool:
        config = AIProviderConfig(
            provider_type=AIProviderType.ANTHROPIC,
            api_key=api_key,
            model=model,
            **kwargs
        )
        provider = AnthropicProvider(config)
        return self.register_provider(provider)

    def add_ollama_provider(
        self,
        model: str = "llama3",
        base_url: str = "http://localhost:11434",
        **kwargs
    ) -> bool:
        config = AIProviderConfig(
            provider_type=AIProviderType.OLLAMA,
            model=model,
            api_base=base_url,
            **kwargs
        )
        provider = OllamaProvider(config)
        return self.register_provider(provider)

    def get_status(self) -> Dict[str, Any]:
        return {
            "enabled": self._enabled,
            "default_provider": self._default_provider.value if self._default_provider else None,
            "available_providers": [p.value for p in self.get_available_providers()],
            "require_human_approval": self._require_human_approval,
            "request_count": len(self._request_history),
        }


# ─── End of AI Engine ──────────────────────────────────────────────────
