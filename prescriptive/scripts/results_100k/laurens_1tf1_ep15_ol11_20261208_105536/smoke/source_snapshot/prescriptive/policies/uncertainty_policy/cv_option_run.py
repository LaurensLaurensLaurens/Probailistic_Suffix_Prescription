"""Run the existing v5 CV/ERM experiment with the option-network sampler."""


def main():
    # Process-local dependency injection; original modules and policies stay intact.
    from .cv_option_sampler import OptionCVSampler
    from . import cv_sampler
    cv_sampler.CVSampler = OptionCVSampler
    from .run import main as run
    run()


if __name__ == '__main__':
    main()
