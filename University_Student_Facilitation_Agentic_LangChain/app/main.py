
from .assistant import FacilitationSystem
from .langchain_flow import LANGCHAIN_AVAILABLE


def print_debug(result):

    print("\n" + "=" * 60)
    print("             DEVELOPER DEBUG REPORT")
    print("=" * 60)

    print("\nMEMORY INFORMATION")
    print("-" * 40)
    print("Memory saved:", result.get("memory_saved", False))
    print(
        "Previous queries:",
        result.get("remembered_query_count", 0)
    )

    print("\nINSTRUCTION")
    print("-" * 40)
    print(result.get("instruction", "N/A"))

    print("\nROUTING INFORMATION")
    print("-" * 40)
    print("Intent:", result.get("intent", "N/A"))
    print("Department:", result.get("department", "N/A"))
    print("Mode:", result.get("mode", "N/A"))
    print("Latency:", result.get("latency_ms", 0), "ms")

    print("\nTOOLS USED")
    print("-" * 40)

    tools = result.get("tools_used", [])

    if tools:
        for tool in tools:
            print(" -", tool)
    else:
        print(" - No tools used.")

    print("\nEVIDENCE / RETRIEVAL RESULT")
    print("-" * 40)

    citations = result.get("citations", [])

    if citations:
        for item in citations:
            print(
                " - Document:",
                item.get("document_id", "N/A"),
                "| Section:",
                item.get("section", "N/A"),
                "| Chunk:",
                item.get("chunk_id", "N/A")
            )
    else:
        print(" - No supporting evidence found.")

    print("\nVERIFICATION")
    print("-" * 40)
    print(result.get("verification", "N/A"))

    print("\nQUALITY ASSURANCE")
    print("-" * 40)
    print("QA Result:", result.get("qa", "N/A"))

    print("\nESCALATION")
    print("-" * 40)
    print(
        "Human escalation required:",
        result.get("escalation_required", False)
    )

    print("\nAGENT EXECUTION TRACE")
    print("-" * 40)

    trace = result.get("trace", [])

    if trace:
        for item in trace:
            print(
                " -",
                item.get("agent", "Unknown"),
                ":",
                item.get("status", "Unknown")
            )
    else:
        print(" - No agent trace available.")

    print("\n" + "=" * 60)
    print("              END OF DEBUG REPORT")
    print("=" * 60)


def main():

    system = FacilitationSystem()

    print("\n" + "=" * 60)
    print("       UNIVERSITY STUDENT FACILITATION CENTER")
    print("=" * 60)

    print(
        "\nSystem:",
        "LangChain LCEL enabled"
        if LANGCHAIN_AVAILABLE
        else "Offline fallback"
    )

    print("\nAVAILABLE COMMANDS")
    print("-" * 50)
    print(":baseline       - Switch to Baseline RAG")
    print(":agentic        - Switch to Agentic RAG")
    print(":remember       - Save student preference")
    print(":memory         - View saved preferences")
    print(":history        - View previous questions")
    print(":forget         - Delete saved preferences")
    print(":forget-history - Delete saved question history")
    print(":help           - Show commands")
    print(":quit           - Exit application")
    print("-" * 50)

    consent = input(
        "\nAllow local saving of student queries and profile (YES/NO): "
    ).strip().upper()

    save_history = consent == "YES"

    mode = "auto"
    user = "demo-student"

    print("\nStudent Facilitation Center is ready.")

    while True:

        try:

            query = input("\nStudent> ").strip()

            command = query.lower()

            if command == ":quit":
                print("\nThank you for using Student Facilitation Center.")
                break

            if command == ":help":

                print("\nAVAILABLE COMMANDS")
                print(":baseline")
                print(":agentic")
                print(":remember")
                print(":memory")
                print(":history")
                print(":forget")
                print(":forget-history")
                print(":quit")

                continue

            if command == ":baseline":

                mode = "baseline"
                print("Baseline RAG mode selected.")
                continue

            if command == ":agentic":

                mode = "agentic"
                print("Agentic RAG mode selected.")
                continue

            if command == ":remember":

                key = input("Preference key: ").strip()
                value = input("Preference value: ").strip()

                if not save_history:
                    print(
                        "Memory saving is disabled. "
                        "Restart and provide YES to enable it."
                    )
                    continue

                try:

                    system.memory.remember(
                        user,
                        key,
                        value,
                        consent=True
                    )

                    print("Preference saved successfully.")

                except (PermissionError, ValueError) as error:

                    print("Could not save preference:", error)

                continue

            if command == ":memory":

                preferences = system.memory.preferences(user)

                print("\nSAVED STUDENT PROFILE")
                print("-" * 40)

                if preferences:

                    for key, value in preferences.items():
                        print(f"{key}: {value}")

                else:
                    print("No saved preferences.")

                continue

            if command == ":history":

                history = system.memory.recent_episodes(
                    user,
                    limit=50
                )

                print("\nPREVIOUS QUESTIONS")
                print("-" * 40)

                if history:

                    for number, item in enumerate(history, 1):

                        print(f"\n{number}. Question: {item['query']}")
                        print(f"   Answer: {item['outcome']}")

                else:
                    print("No saved history.")

                continue

            if command == ":forget-history":

                system.memory.forget_history(user)

                print("Question history deleted.")
                continue

            if command == ":forget":

                system.memory.forget(user)

                print("Student preferences deleted.")
                continue

            if not query:
                continue

            # Execute the student facilitation system.
            result = system.answer(
                query,
                user_id=user,
                mode=mode,
                remember_query=save_history
            )

            # ------------------------------------------
            # Display actual assistant response.
            # ------------------------------------------

            print("\n" + "=" * 60)
            print("                 ASSISTANT RESPONSE")
            print("=" * 60)

            print(
                result.get(
                    "answer",
                    "Sorry, no answer was generated."
                )
            )

            print("=" * 60)

            # ------------------------------------------
            # Automatically display developer report.
            # ------------------------------------------

            print_debug(result)

        except KeyboardInterrupt:

            print("\n\nApplication stopped.")
            break

        except Exception as error:

            print("\nAPPLICATION ERROR:", error)


if __name__ == "__main__":
    main()
