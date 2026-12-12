def generate_answer(query, results):

    if not results:
        return "No relevant information was found."

    answer = f"Here is what I found about {query}:\n\n"

    for i, result in enumerate(results, start=1):
        answer += f"{result['title']}: "
        answer += f"{result['content']} [{i}]\n\n"

    return answer