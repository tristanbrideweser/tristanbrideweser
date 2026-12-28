import os
import re
import requests
from datetime import datetime, timezone

GH_USERNAME = os.environ["GH_USERNAME"]
GH_TOKEN = os.environ["GH_TOKEN"]
README_PATH = "README.md"

HEADERS = {
    "Authorization": f"Bearer {GH_TOKEN}",
    "Accept": "application/vnd.github+json",
}

def fetch_featured_repos(topic="featured", limit=5):
    query = """
    query($user: String!, $limit: Int!) {
      user(login: $user) {
        repositories(
          first: $limit,
          privacy: PUBLIC,
          orderBy: {field: PUSHED_AT, direction: DESC},
          isFork: false
        ) {
          nodes {
            name
            url
            description
            pushedAt
            primaryLanguage { name }
            repositoryTopics(first: 10) {
              nodes { topic { name } }
            }
          }
        }
      }
    }
    """
    resp = requests.post(
        "https://api.github.com/graphql",
        json={"query": query, "variables": {"user": GH_USERNAME, "limit": 30}},
        headers=HEADERS,
        timeout=15,
    )
    resp.raise_for_status()
    nodes = resp.json()["data"]["user"]["repositories"]["nodes"]

    filtered = [
        r for r in nodes
        if any(t["topic"]["name"] == topic for t in r["repositoryTopics"]["nodes"])
    ]
    return filtered[:limit]

def format_repos_table(repos):
    if not repos:
        return "_No featured repositories found._"
    lines = [
        "| Project | Description | Lang | Updated |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for r in repos:
        desc = (r["description"] or "").replace("|", "\\|")
        lang = r["primaryLanguage"]["name"] if r["primaryLanguage"] else "—"
        updated = r["pushedAt"][:10]
        lines.append(f"| [{r['name']}]({r['url']}) | {desc} | `{lang}` | {updated} |")
    return "\n".join(lines)

def replace_section(content, section_name, new_body):
    pattern = re.compile(
        rf"(<!-- START_SECTION:{section_name} -->).*?(<!-- END_SECTION:{section_name} -->)",
        re.DOTALL,
    )
    replacement = rf"\1\n{new_body}\n\2"
    return pattern.sub(replacement, content)

def main():
    with open(README_PATH, "r", encoding="utf-8") as f:
        readme = f.read()

    repos = fetch_featured_repos(topic="featured", limit=5)
    readme = replace_section(readme, "active_projects", format_repos_table(repos))

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    readme = replace_section(readme, "last_updated", f"_Last synced: {now}_")

    with open(README_PATH, "w", encoding="utf-8") as f:
        f.write(readme)

if __name__ == "__main__":
    main()