import {useEffect, useState} from "react";

export default function TripMenuPage() {

    const items = [
        {
            id: 1,
            title: "Wowwwww",
            start_date: "2023-01-01",
            end_date: "2023-01-07",
        },
        {
            id: 2,
            title: "Magic Trip",
            start_date: "2023-01-02",
            end_date: "2023-01-21",
        }
    ]

    return (

        <div className="home-page">
            <h1>Trips</h1>
            
            <button className="create-new-trip-button" onClick={() => window.location.href = "/new-trip"}>
                Create a new trip!
            </button>

            {items.map((item) => (
                <div key={item.id} className="trip-item" onClick={() => window.location.href = `/trips/${item.id}`}>
                    <div className="trip-item-details">
                        <h2 className="trip-title">{item.title}</h2>
                        <p className="trip-dates">{item.start_date} - {item.end_date}</p>
                    </div>
                    <button className="view-trip-details-button" onClick={(e) => { e.stopPropagation(); window.location.href = `/trips/${item.id}` }}>
                        View Trip
                    </button>
                </div>
            ))}

        </div>
    )
}