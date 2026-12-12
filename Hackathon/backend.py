def search_web(query):

    if query.strip().lower() == "test error":
        raise ConnectionError("Simulated API failure")

    results = [
        {
            "title": "Community Coding Workshop",
            "content": "Free Python workshop on Saturday.",
            "url": "https://example.com/workshop"
        },
        {
            "title": "Chicago Tech Meetup",
            "content": "Networking event for developers.",
            "url": "https://example.com/meetup"
        },
        {
            "title": "Chicago Tavily Conference",
            "content": "Networking event for developers.",
            "url": "https://example.com/conference"
        },
        {
            "title": "Chicago Tavily X Claude",
            "content": "Networking event for developers.",
            "url": "https://example.com/TavilyXClaude"
        },
        {
            "title": "Chicago Ferris Conference",
            "content": "Networking event for developers.",
            "url": "https://example.com/ferris"
        }
    ]

    filtered_results = []

    for result in results:
        if (query.strip().lower() in result["title"].lower()
            or query.strip().lower() in result["content"].lower()):
            filtered_results.append(result)

    return filtered_results


if __name__ == "__main__":
    results = search_web("Chicago")

    for result in results:
        print(result["title"])
        print(result["content"])
        print(result["url"])
        print("----------------")
