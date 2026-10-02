
function NewTripForm() {
  return (
    <div className="form">
        <h1 className="new-trip-header">New Trip</h1>
        <div className="section">
            <h2 className="label">Trip Title</h2>
            <input className="text-wrapper" type="text" placeholder="Enter trip title"></input>
        </div>
        <div className="row">
            <div className="section row-element">
                <h2 className="label">Start Date</h2>
                <input className="value" type="date"></input>
            </div>
            <div className="section row-element">
                <h2 className="label">End Date</h2>
                <input className="value" type="date"></input>
            </div>
            <div className="section row-element">
                <h2 className="label">Budget</h2>
                <input className="text-wrapper" type="number" placeholder="Enter budget"></input>
            </div>
        </div>
        <div className="sectioncheckbox-and-label">
            <input type="checkbox"></input>
            <h2 className="label-2">Participants can edit</h2>
        </div>
        <button className="button" type="submit" onClick={() => {alert("Trip created!")}}>Create Trip</button>
    </div>
  );
};

export default NewTripForm;
