import matplotlib.pyplot as plt
from rag_service import compare_ask_question

TEST_QUESTIONS = [
    "What is a variable in C?",
    "What are the basic data types in C?",
    "What is a pointer in C?",
    "What is a common beginner error with pointers?",
    "How do you declare and use a variable in C?",
]


def run_benchmark():
    gemini_latencies, groq_latencies = [], []
    gemini_words, groq_words = [], []

    print("=== Running Parallel Model Benchmark (Gemini vs Groq) ===\n")

    for i, q in enumerate(TEST_QUESTIONS, 1):
        print(f"[{i}/{len(TEST_QUESTIONS)}] Question: {q}")
        res = compare_ask_question(q, top_k=4, skill_level="Beginner")
        comp = res["comparison"]

        g = comp["gemini"]
        q_mod = comp["groq"]

        if g["status"] == "success":
            gemini_latencies.append(g["latency_sec"])
            gemini_words.append(g["word_count"])
        if q_mod["status"] == "success":
            groq_latencies.append(q_mod["latency_sec"])
            groq_words.append(q_mod["word_count"])

        print(
            f"  -> Gemini: {g.get('latency_sec')}s | {g.get('word_count', 0)} words | {g['status']}")
        print(
            f"  -> Groq  : {q_mod.get('latency_sec')}s | {q_mod.get('word_count', 0)} words | {q_mod['status']}\n")

    avg_g_lat = round(sum(gemini_latencies) /
                      len(gemini_latencies), 2) if gemini_latencies else 0
    avg_q_lat = round(sum(groq_latencies) /
                      len(groq_latencies), 2) if groq_latencies else 0
    avg_g_words = round(sum(gemini_words) /
                        len(gemini_words), 1) if gemini_words else 0
    avg_q_words = round(sum(groq_words) / len(groq_words),
                        1) if groq_words else 0

    print("=== SUMMARY ===")
    print(
        f"Gemini (gemini-3.5-flash-lite) -> Avg Latency: {avg_g_lat}s | Avg Words: {avg_g_words}")
    print(
        f"Groq   (openai/gpt-oss-120b)   -> Avg Latency: {avg_q_lat}s | Avg Words: {avg_q_words}")

    # Generate Comparison Bar Chart
    models = ["Gemini\n(3.5-flash-lite)", "Groq\n(gpt-oss-120b)"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))

    ax1.bar(models, [avg_g_lat, avg_q_lat], color=["#4285F4", "#F55036"])
    ax1.set_title("Avg Response Time (Lower is Better)")
    ax1.set_ylabel("Seconds")

    ax2.bar(models, [avg_g_words, avg_q_words], color=["#4285F4", "#F55036"])
    ax2.set_title("Avg Response Length (Detail)")
    ax2.set_ylabel("Word Count")

    plt.tight_layout()
    plt.savefig("model_comparison.png", dpi=150)
    print("\nChart saved as: model_comparison.png")


if __name__ == "__main__":
    run_benchmark()
