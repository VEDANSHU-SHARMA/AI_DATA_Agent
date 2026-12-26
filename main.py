from agents.data_agent import data_agent
from langchain_core.messages import HumanMessage

if __name__ == "__main__":
    # Try one of these:
    # question = "Which 5 cities generate the highest total fare from completed rides? Show city, number of rides and total fare."
    # question = "I want to extract the data from the API endpoint 'https://pokeapi.co/api/v2/pokemon' and save it to data/extract folder in csv format"
    # question = "Which 5 cities generate the highest total fare from completed rides? Show city, number of rides and total fare."
    # question = "Filter /Users/vedanshusharma/Desktop/AI-Data-Agent/data/users.csv to rows where first_name starts with V, keep the first 5, and save as csv in /Users/vedanshusharma/Desktop/AI-Data-Agent/data/transform."
    # question = "How many users are there in total ?"
    # question = "What are the different payment methods we have?"
    # question = "Filter /Users/vedanshusharma/Desktop/AI_Data_Agent/data/users.csv to rows where user_type is driver, sort by signup_date oldest first, keep 5, and save as json in /Users/vedanshusharma/Desktop/AI_Data_Agent/data/transform"
    # question = "What is the total payment amount for each payment method?"
    # question = "What is the total completed payment amount for each payment method?"
    question = "Extract data from 'https://randomuser.me/api/?results=50' and save it to data/extract as csv. Then from data/extract/extracted_data.csv keep rows where dob.age is above 30, sort by dob.age, and save as json in data/transform/users_above_30.json"


    response = data_agent.invoke(
        {"messages": [HumanMessage(content=question)], "route_response": ""}
    )

    print("ROUTE:", response["route_response"])
    print("\nFINAL ANSWER:\n", response["messages"][-1].content)


