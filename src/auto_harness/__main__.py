from .runner import (
    run_experiment,
    print_summary,
    save_results,
)


def main() -> None:

    dataset_path = "datasets/basic_tasks_v1.json"
    output_path = "results/run_001.json"

    results = run_experiment(dataset_path)

    print_summary(results)

    save_results(results, output_path)


if __name__ == "__main__":
    main()