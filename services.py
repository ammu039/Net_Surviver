
def get_services():

    return [
        {
            "name": "Hospital",
            "source": "ISP",
            "target": "Hospital",
            "priority": 1,
            "category": "Critical",
            "bandwidth": 25,
            "min_bandwidth": 20,
            "max_latency": 50
        },
        {
            "name": "Emergency",
            "source": "ISP",
            "target": "Emergency",
            "priority": 1,
            "category": "Critical",
            "bandwidth": 20,
            "min_bandwidth": 15,
            "max_latency": 50
        },
        {
            "name": "Banking",
            "source": "ISP",
            "target": "Banking",
            "priority": 2,
            "category": "Essential",
            "bandwidth": 15,
            "min_bandwidth": 10,
            "max_latency": 100
        },
        {
            "name": "Government",
            "source": "ISP",
            "target": "Government",
            "priority": 2,
            "category": "Essential",
            "bandwidth": 15,
            "min_bandwidth": 10,
            "max_latency": 100
        },
        {
            "name": "Browsing",
            "source": "ISP",
            "target": "Browsing",
            "priority": 3,
            "category": "Normal",
            "bandwidth": 10,
            "min_bandwidth": 5,
            "max_latency": 200
        },
        {
            "name": "Streaming",
            "source": "ISP",
            "target": "Streaming",
            "priority": 3,
            "category": "Normal",
            "bandwidth": 30,
            "min_bandwidth": 5,
            "max_latency": 200
        }
    ]
