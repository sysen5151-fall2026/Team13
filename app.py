# Entry point. Chapter 2 walking skeleton: UC.1 end to end with stubs.

from job_seeker_interface import request_recommendations, display_recommendations

def main():
    message = request_recommendations("JS-001")   # step 1
    display_recommendations(message)              # step 10

if __name__ == "__main__":
    main()