
import json
from pathlib import Path

# from lead_gen.internship.main import run_internship_pipeline
# from lead_gen.freelance.main import run_freelance_pipeline


ROOT_DIR = (
    Path(__file__)
    .resolve()
    .parent
    .parent
)

CONFIG_PATH = (
    ROOT_DIR
    / "data"
    / "config.json"
)

PARSED_DATA_PATH = (
    ROOT_DIR
    / "data"
    / "parsed_data.json"
)


def load_json(
    path: Path,
):

    if not path.exists():

        raise FileNotFoundError(
            f"File not found:\n{path}"
        )

    with open(
        path,
        "r",
        encoding="utf-8",
    ) as f:

        return json.load(f)


def main():

    print(
        "\n========== Lead Generation ==========\n"
    )

    config = load_json(
        CONFIG_PATH
    )

    parsed_data = load_json(
        PARSED_DATA_PATH
    )

    mode = (
        config
        .get(
            "mode"
        )
    )

    print(
        f"Mode detected: {mode}\n"
    )

    if mode == "internship":

        # run_internship_pipeline(
            parsed_data,
    #         config,
    #     )

    # elif mode == "clients":

    #     run_freelance_pipeline(
    #         parsed_data,
    #         config,
    #     )

    # else:

    #     raise ValueError(
    #         f"Unknown mode '{mode}'"
    #     )


if __name__ == "__main__":

    main()

