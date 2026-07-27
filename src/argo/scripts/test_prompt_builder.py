from argo.ai.prompt_builder import PromptBuilder
from argo.memory.models import Memory, MemoryCategory


def main() -> None:
    builder = PromptBuilder()

    request = builder.build(
        user_message="Dove vivo e che lavoro faccio?",
        memories=[
            Memory(
                category=MemoryCategory.LOCATION,
                value="Brescia",
            ),
            Memory(
                category=MemoryCategory.PROFESSION,
                value="Produttore musicale",
            ),
        ],
    )

    for message in request.messages:
        print("=" * 60)
        print(message.role.value.upper())
        print("=" * 60)
        print(message.content)
        print()


if __name__ == "__main__":
    main()
