import { NextResponse } from "next/server";

const API_KEY = process.env.OPENROUTER_API_KEY || "";

export async function POST(request: Request) {
  try {
    const body = await request.json();
    const { message } = body;
    
    if (!message) {
      return NextResponse.json({ error: "Message is required" }, { status: 400 });
    }
    
    if (!API_KEY) {
      return NextResponse.json({ 
        success: false,
        error: "OpenRouter API key not configured. Set OPENROUTER_API_KEY environment variable."
      }, { status: 500 });
    }

    const response = await fetch("https://openrouter.ai/api/v1/chat/completions", {
      method: "POST",
      headers: {
        "Authorization": `Bearer ${API_KEY}`,
        "Content-Type": "application/json",
        "HTTP-Referer": "https://football-intelligence.vercel.app",
        "X-Title": "Football Intelligence",
      },
      body: JSON.stringify({
        model: "google/gemini-2.0-flash-thinking-exp:online",
        messages: [
          { role: "system", content: "You are a concise football analysis assistant." },
          { role: "user", content: message },
        ],
        max_tokens: 400,
        temperature: 0.4,
      }),
    });

    const data = await response.json();
    
    return NextResponse.json({
      success: response.ok,
      content: data.choices?.[0]?.message?.content || "",
      model: data.model,
      provider: "openrouter",
      latency_ms: 0,
      tokens: data.usage?.total_tokens || 0,
      error: data.error?.message,
    });
  } catch (error) {
    return NextResponse.json({
      success: false,
      error: error instanceof Error ? error.message : "Unknown error",
    }, { status: 500 });
  }
}

export async function GET() {
  return NextResponse.json({
    configured: !!API_KEY,
    message: API_KEY ? "OpenRouter configured" : "Set OPENROUTER_API_KEY to enable AI features",
  });
}
