import argparse

from pathlib import Path

from . import __version__
from .agent import MockAgent
from .loader import load_dataset
from .reporting import print_summary, save_results
from .runner import run_experiment
from .schemas import ExperimentMetadata
from .tracking import generate_run_id, get_timestamp


def create_parser() -> argparse.ArgumentParser:
    """Create the command-line interface."""

    parser = argparse.ArgumentParser(
        prog="auto_harness",
        description="Adaptive Auto Harness for Agent Evaluation",
    )

    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path("datasets/basic_tasks_v1.json"),
        help="Path to the JSON dataset",
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("results"),
        help="Directory for experiment reports",
    )

    parser.add_argument(
        "--name",
        type=str,
        default="baseline_evaluation",
        help="Name of the experiment",
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    return parser


def main() -> None:

    parser = create_parser()

    args = parser.parse_args()

    try:
        dataset_version, tasks = load_dataset(args.dataset)

    except (OSError, ValueError) as error:
        parser.error(str(error))

    agent = MockAgent()

    metadata = ExperimentMetadata(
        run_id=generate_run_id(),
        experiment_name=args.name,
        timestamp=get_timestamp(),
        dataset_path=str(args.dataset),
        dataset_version=dataset_version,
        agent_name=agent.__class__.__name__,
        harness_version=__version__,
    )

    print("=" * 60)
    print(f"       Adaptive Auto Harness v{__version__}")
    print("=" * 60)

    print(f"Run ID       : {metadata.run_id}")
    print(f"Experiment   : {metadata.experiment_name}")
    print(f"Dataset      : {metadata.dataset_path}")
    print(f"Dataset Ver. : {metadata.dataset_version}")
    print(f"Agent        : {metadata.agent_name}")
    print(f"Total Tasks  : {len(tasks)}")
    print(f"Timestamp    : {metadata.timestamp}")
    print()

    results = run_experiment(tasks, agent)

    print_summary(results)

    try:
        output_path = save_results(
            results=results,
            metadata=metadata,
            output_dir=args.output_dir,
        )

    except OSError as error:
        parser.error(f"Could not save report: {error}")

    print(f"\nResults saved to {output_path}")


if __name__ == "__main__":
    main()