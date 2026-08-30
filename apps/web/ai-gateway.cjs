# Football Intelligence - AI Gateway (OpenRouter)
# Free/paid model routing with automatic fallback.

const API_KEY = process.env.OPENROUTER_API_KEY || '';
const OPENROUTER_URL = 'https://openrouter.ai/api/v1/chat/completions';

const FREE_MODELS = [
  'minimax/minimax-m3:free',
  'minimax/minimax-m2.7:free',
  'nvidia/nemotron-3.5-lightning:free',
  'google/gemma-4-26b-a4b-it:free',
  'nvidia/nemotron-3-super-120b-a12b:free',
  'poolside/laguna-s-2.1:free',
];

const CHEAP_MODELS = [
  'google/gemini-2.0-flash-thinking-exp:online',
  'anthropic/claude-3-haiku:beta',
  'openai/gpt-3.5-turbo',
];

const STANDARD_MODELS = [
  'google/gemini-pro',
  'anthropic/claude-3.5-haiku',
];

const MODELS_BY_TIER = {
  free: FREE_MODELS,
  cheap: CHEAP_MODELS,
  standard: STANDARD_MODELS,
};

class AIGateway {
  constructor(apiKey) {
    this.apiKey = apiKey;
    this.sessionStats = {
      total: 0,
      successes: 0,
      fallbacks: 0,
      errors: 0,
      lastError: null,
    };
  }

  async complete(systemPrompt, userPrompt, taskType, maxTokens = 400, temperature = 0.4) {
    const tier = this.chooseTier(taskType);
    const models = MODELS_BY_TIER[tier] || MODELS_BY_TIER.free;
    
    this.sessionStats.total++;
    
    for (const model of models) {
      try {
        const startTime = Date.now();
        const response = await fetch(OPENROUTER_URL, {
          method: 'POST',
          headers: {
            'Authorization': `Bearer ${this.apiKey}`,
            'Content-Type': 'application/json',
            'HTTP-Referer': 'https://football-intelligence.vercel.app',
            'X-Title': 'Football Intelligence',
          },
          body: JSON.stringify({
            model,
            messages: [
              { role: 'system', content: systemPrompt },
              { role: 'user', content: userPrompt },
            ],
            max_tokens: maxTokens,
            temperature,
          }),
        });
        
        const latency = Date.now() - startTime;
        
        if (response.ok) {
          const data = await response.json();
          this.sessionStats.successes++;
          return {
            success: true,
            content: data.choices?.[0]?.message?.content || '',
            modelUsed: data.model,
            provider: 'openrouter',
            latencyMs: latency,
            tokensUsed: data.usage?.total_tokens || 0,
          };
        }
        
        console.warn(`Model ${model} failed: ${response.status}`);
      } catch (error) {
        console.warn(`Model ${model} error:`, error.message);
      }
    }
    
    this.sessionStats.errors++;
    this.sessionStats.lastError = 'All models failed';
    return {
      success: false,
      content: '',
      error: 'All AI models failed. Check API key configuration.',
      modelUsed: null,
      provider: 'openrouter',
      latencyMs: 0,
      tokensUsed: 0,
    };
  }

  chooseTier(taskType) {
    switch (taskType) {
      case 'deep_reasoning':
        return 'standard';
      case 'fast_analysis':
        return 'cheap';
      default:
        return 'free';
    }
  }

  health() {
    return {
      apiKeyConfigured: !!this.apiKey,
      totalCandidates: [...FREE_MODELS, ...CHEAP_MODELS, ...STANDARD_MODELS].length,
      enabledCandidates: this.apiKey ? 3 : 0,
      sessionStats: this.sessionStats,
      models: MODELS_BY_TIER,
    };
  }
}

let _gateway = null;
function getAIGateway(apiKey) {
  if (!_gateway) {
    _gateway = new AIGateway(apiKey);
  }
  return _gateway;
}

module.exports = { AIGateway, getAIGateway };
