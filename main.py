from choosing.main import main as choosing_main
from lead_gen.main import main as lead_gen_main

# Future imports
# from message_generator.main import main as message_main
# from queue.main import main as queue_main
# from sender.main import main as sender_main


def main():

    print("\n========== AI SDR ==========\n")

    # Stage 1
    print("Stage 1 : Assessment")
    choosing_main()

    # Stage 2
    print("\nStage 2 : Lead Generation")
    lead_gen_main()

    # Stage 3
    # print("\nStage 3 : Message Generation")
    # message_main()

    # Stage 4
    # print("\nStage 4 : Queue")
    # queue_main()

    # Stage 5
    # print("\nStage 5 : Sender")
    # sender_main()

    print("\nPipeline completed.")


if __name__ == "__main__":
    main()