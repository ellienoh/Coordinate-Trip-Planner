import "./newTripForm.css";

function NewTripForm() {
  return (
    <div className="form">
        <div className="new-trip-header">New Trip</div>
        <div className="trip-title">
            <div className="label">Trip Title</div>
            <div className="input">
                <input className="text-wrapper" type="text" placeholder="Enter trip title"></input>
            </div>
        </div>
        <div className="row">
            <div className="row-element">
                <div className="label">Start Date</div>
                <input className="value" type="date"></input>
            </div>
            <div className="row-element">
                <div className="label">End Date</div>
                <input className="value" type="date"></input>
            </div>
            <div className="row-element budget">
                <div className="label">Budget</div>
                <div className="input">
                    <input className="text-wrapper" type="text" placeholder="Enter trip title"></input>
                </div>
            </div>
        </div>
        <div className="edit-permission">
            <div className="checkbox-and-label">
                <input type="checkbox"></input>
                <div className="label-2">Participants can edit</div>
            </div>
        </div>
        <button className="button-group">
            <button className="button">
                <input type="button-2" value="Submit" className="button-1"></input>
            </button>
        </button>
    </div>
  );
};

export default NewTripForm;
